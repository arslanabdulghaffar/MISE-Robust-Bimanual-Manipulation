"""Build component-role table and provenance for manual vector specifications."""
from __future__ import annotations
import json
from pathlib import Path
from publication_common_v02 import ROOT, BASE_SHA, VERSION, source, save_table, table_md, sha256

ROWS = [
    ["Parser + DAG validator", "Deterministic", "Bounded command; registered signatures", "Construct/check graph and supported order", "No dynamic privileged input", "Not a learned/general planner"],
    ["Progress classifier", "Learned", "Overhead RGB + fixed-vocabulary text", "Seven logits; predicted phase 0–6; confidence", "None", "No motor output; no DAG input"],
    ["Authorization rule", "Deterministic", "Prediction; eligible phase; completed IDs", "Accept eligible/completed-progress or stop", "None", "WAIT 0 is not a waiting loop"],
    ["Camera-guided skills", "Deterministic", "Calibrated detections; robot joints/kinematics/history", "Registered joint targets and gripper commands", "No dynamic object/contact truth", "Not learned or continuous visual servoing"],
    ["Online verification", "Deterministic", "Endpoint RGB and command history", "Image checks; pick/handoff command records", "None", "Commanded transfer is not physical certification"],
    ["Adaptive recovery", "Deterministic", "Current detections; registry metadata; budgets", "Select/parameterize finite correction or stop", "None", "No learned recovery; flags are declared metadata"],
    ["Physical evaluator", "Evaluation only", "Privileged poses, velocities, contacts", "Scene-specific physical predicates and violations", "Yes, read-only scoring", "No feedback; not formal/hardware safety"],
    ["Direct-write audit", "Research integrity", "Four object free-joint qpos blocks around advance", "Report detected net direct writes", "Yes, read-only audit", "Not all mutations; excludes initialization and drawer"],
    ["Readiness / dwell intervention", "Research-only deterministic", "Final 10 measured receiver-gripper joint samples", "Frozen SD rule; optional fixed 1-s hold", "Only offline evaluator labels", "Separate from VLA gate and production controller"],
]


def main():
    paths = {
        "src/mise/planner.py": ["RuleBasedPlanner", "validate_plan_graph", "unordered_task dependency construction"],
        "src/mise/full_task.py": ["_SIGNATURES", "validate_full_plan", "FullTaskController.advance", "_prepare_step", "_verify_step", "recovery registry"],
        "src/mise/learning/vla_planner.py": ["VLAPlanner", "tokenize"],
        "src/mise/learning/vla_runtime.py": ["TorchVLAPlanner.predict"],
        "src/mise/full_vision.py": ["calibrated object/handle/utensil localization"],
        "src/mise/supervisor.py": ["RecoveryCandidate.expected_cost", "RecoverySupervisor.decide"],
        "src/mise/evaluation.py": ["TaskEvaluator", "_update_handoff", "_contacts"],
        "scripts/run_vla_closed_loop_50.py": ["episode", "step authorizer callback", "direct object write check", "success aggregation"],
        "eval/research/vla_closed_loop_50_protocol.yaml": ["authorization", "models", "variants", "integrity"],
        "eval/research/handoff_readiness_threshold.yaml": ["threshold", "window_frames", "decision_rule"],
        "eval/research/handoff_dwell_confirm_protocol.yaml": ["intervention", "variants", "primary endpoint"],
        "artifacts/research/vla_closed_loop_50_episodes/seed_9001_vla_2026.json": ["result.completed_steps", "result.decisions"],
    }
    sources = [source(p, fields, "implemented component/interface; not a statistical sample") for p, fields in paths.items()]
    headers = ["Component", "Type", "Runtime inputs", "Authority", "Privileged-state access", "Boundary"]
    caption = "Table 1. Component roles and information boundaries. Research-only readiness/dwell is not the learned VLA gate. Privileged scoring does not feed the execution policy."
    note = "Table 1 records precise roles; manual Figure 1 depicts information flow. This conceptual overlap is intentional, not duplicated numerical evidence. Source symbols/paths and SHA-256 hashes are retained in the companion provenance."
    markdown = "### Table 1. System component roles\n\n"+table_md(headers, ROWS)+"\n\n"+note+"\n"
    generator = {"path": "paper/scripts/build_roles_table_v02.py", "sha256": sha256(Path(__file__))}
    helper = {"path": "paper/scripts/publication_common_v02.py", "sha256": sha256(ROOT/"paper/scripts/publication_common_v02.py")}
    details = {"generator": generator, "helper": helper, "caption": caption,
               "sources": sources, "sample_units": "component definitions, not observations",
               "transformations": ["Manual source-grounded classification into role/input/authority/boundary fields"],
               "statistics": "None: architectural description", "limitations": ["Structural checks do not prove physical feasibility or safety"]}
    save_table("table-1-roles", markdown, {"headers": headers, "rows": ROWS}, details)
    spec = ROOT/"paper/drawio-specifications-v0.2.md"
    out = ROOT/"paper/drawio-specifications-v0.2.provenance.json"
    if out.exists():
        current = json.loads(out.read_text())
        if current.get("frozen_research_head") != BASE_SHA:
            raise ValueError("Refusing to replace unrelated provenance")
    document = {"schema": "mise.publication.manual-vector-specification.v1", "version": VERSION,
                "frozen_research_head": BASE_SHA, "new_experiments": False,
                "generator": generator, "helper": helper,
                "source_files": sources, "sample_units": "source-defined structures; observed clean route sequence",
                "transformations": ["Map information flow to specified boxes/arrows", "Separate dependency graph from non-time-scaled registered schedule"],
                "statistics": "No performance estimates in manual architecture figures",
                "figures": {"1": "Full MISE system architecture", "2": "Validated task DAG and execution structure"},
                "output": {"path": spec.relative_to(ROOT).as_posix(), "sha256": sha256(spec)},
                "delivery": "Detailed specification only; editable draw.io source and vector export to be recreated manually"}
    # This new publication manifest is generated data, not an experimental artifact.
    if out.relative_to(ROOT).as_posix() != "paper/drawio-specifications-v0.2.provenance.json":
        raise ValueError("Invalid output")
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False)+"\n")


if __name__ == "__main__":
    main()
