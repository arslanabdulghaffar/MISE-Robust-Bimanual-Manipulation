### Table 1. System component roles

| Component | Type | Runtime inputs | Authority | Privileged-state access | Boundary |
| --- | --- | --- | --- | --- | --- |
| Parser + DAG validator | Deterministic | Bounded command; registered signatures | Construct/check graph and supported order | No dynamic privileged input | Not a learned/general planner |
| Progress classifier | Learned | Overhead RGB + fixed-vocabulary text | Seven logits; predicted phase 0–6; confidence | None | No motor output; no DAG input |
| Authorization rule | Deterministic | Prediction; eligible phase; completed IDs | Accept eligible/completed-progress or stop | None | WAIT 0 is not a waiting loop |
| Camera-guided skills | Deterministic | Calibrated detections; robot joints/kinematics/history | Registered joint targets and gripper commands | No dynamic object/contact truth | Not learned or continuous visual servoing |
| Online verification | Deterministic | Endpoint RGB and command history | Image checks; pick/handoff command records | None | Commanded transfer is not physical certification |
| Adaptive recovery | Deterministic | Current detections; registry metadata; budgets | Select/parameterize finite correction or stop | None | No learned recovery; flags are declared metadata |
| Physical evaluator | Evaluation only | Privileged poses, velocities, contacts | Scene-specific physical predicates and violations | Yes, read-only scoring | No feedback; not formal/hardware safety |
| Direct-write audit | Research integrity | Four object free-joint qpos blocks around advance | Report detected net direct writes | Yes, read-only audit | Not all mutations; excludes initialization and drawer |
| Readiness / dwell intervention | Research-only deterministic | Final 10 measured receiver-gripper joint samples | Frozen SD rule; optional fixed 1-s hold | Only offline evaluator labels | Separate from VLA gate and production controller |

Table 1 records precise roles; manual Figure 1 depicts information flow. This conceptual overlap is intentional, not duplicated numerical evidence. Source symbols/paths and SHA-256 hashes are retained in the companion provenance.
