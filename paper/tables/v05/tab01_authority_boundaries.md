**Table 1. Components and authority boundaries**

| Component | Authority | Boundary |
| --- | --- | --- |
| Instruction + RGB | Observed inputs | No physical truth, scheduler ID or evaluator certificate supplied to network |
| Progress classifier | Predicts class 0–6 | Task-specific; no arbitrary next-action or motor authority |
| Validated DAG + gate | Schedules eₜ; accepts legal class | Legal set uses eₜ and largest completed ID 1–6; mug 7 excluded |
| Bimanual executor | Deterministic joint-motion programs | Camera-guided localization; no learned low-level policy |
| Online verification | Camera checks / commanded-step bookkeeping | Spoon presentation and commanded transfer are not contact certificates |
| Recovery registry | Bounded feasible corrections | Fixed-score / feasibility filtering; not learned recovery ranking |
| Independent evaluator | Physical scoring | Contact history, retention, placement and forbidden-collision checks; no feedback to gate |

The separation is implemented within one specialized task; graph validation is not general physical feasibility verification.
