# Supplementary Table S1. Expanded component responsibilities

Information and authority boundaries in the frozen simulated system. The learned classifier estimates phase; deterministic authorization and registered camera-guided motor skills execute the task. Privileged physical state is reserved for independent evaluation/audit, not policy feedback. Readiness/dwell is a separate research intervention, not part of the frozen VLA controller. No statistical population is implied by these definitions.

## Parser + DAG validator

| Field | Responsibility / boundary |
| --- | --- |
| Type | Deterministic |
| Runtime inputs | Bounded command; registered signatures |
| Authority | Construct/check graph and supported order |
| Privileged-state access | No dynamic privileged input |
| Boundary | Not a learned/general planner |

## Progress classifier

| Field | Responsibility / boundary |
| --- | --- |
| Type | Learned |
| Runtime inputs | Overhead RGB + fixed-vocabulary text |
| Authority | Seven logits; predicted phase 0–6; confidence |
| Privileged-state access | None |
| Boundary | No motor output; no DAG input |

## Authorization rule

| Field | Responsibility / boundary |
| --- | --- |
| Type | Deterministic |
| Runtime inputs | Prediction; eligible phase; completed IDs |
| Authority | Accept eligible/completed-progress or stop |
| Privileged-state access | None |
| Boundary | WAIT 0 is not a waiting loop |

## Camera-guided skills

| Field | Responsibility / boundary |
| --- | --- |
| Type | Deterministic |
| Runtime inputs | Calibrated detections; robot joints/kinematics/history |
| Authority | Registered joint targets and gripper commands |
| Privileged-state access | No dynamic object/contact truth |
| Boundary | Not learned or continuous visual servoing |

## Online verification

| Field | Responsibility / boundary |
| --- | --- |
| Type | Deterministic |
| Runtime inputs | Endpoint RGB and command history |
| Authority | Image checks; pick/handoff command records |
| Privileged-state access | None |
| Boundary | Commanded transfer is not physical certification |

## Adaptive recovery

| Field | Responsibility / boundary |
| --- | --- |
| Type | Deterministic |
| Runtime inputs | Current detections; registry metadata; budgets |
| Authority | Select/parameterize finite correction or stop |
| Privileged-state access | None |
| Boundary | No learned recovery; flags are declared metadata |

## Physical evaluator

| Field | Responsibility / boundary |
| --- | --- |
| Type | Evaluation only |
| Runtime inputs | Privileged poses, velocities, contacts |
| Authority | Scene-specific physical predicates and violations |
| Privileged-state access | Yes, read-only scoring |
| Boundary | No feedback; not formal/hardware safety |

## Direct-write audit

| Field | Responsibility / boundary |
| --- | --- |
| Type | Research integrity |
| Runtime inputs | Four object free-joint qpos blocks around advance |
| Authority | Report detected net direct writes |
| Privileged-state access | Yes, read-only audit |
| Boundary | Not all mutations; excludes initialization and drawer |

## Readiness / dwell intervention

| Field | Responsibility / boundary |
| --- | --- |
| Type | Research-only deterministic |
| Runtime inputs | Final 10 measured receiver-gripper joint samples |
| Authority | Frozen SD rule; optional fixed 1-s hold |
| Privileged-state access | Only offline evaluator labels |
| Boundary | Separate from VLA gate and production controller |

Full precision and source selectors: [table-s1-roles.json](table-s1-roles.json) and [provenance](table-s1-roles.provenance.json). Descriptive republication of frozen records; no new experiments.
