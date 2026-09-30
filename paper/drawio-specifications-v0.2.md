# Manual draw.io specifications — manuscript v0.2

Frozen research base: `c9e89153fe4fcde1afa4720f800f681efcbad108`. These specifications describe the implemented framework, not a proposed controller. No architecture/DAG bitmap is supplied. Create editable `.drawio` sources manually, then export SVG/PDF with embedded or outlined fonts. Figures A–G are separate programmatic evidence figures.

## Shared visual grammar

- Learned component: pale blue fill `#D9EAF7`, blue border `#0072B2`; label **LEARNED** as well as using color.
- Deterministic parsing, authorization, motion, and recovery: pale amber `#FFF0CC`, border `#B87900`; label **DETERMINISTIC**.
- Independent scoring: pale green `#DDF2E8`, border `#009E73`; label **EVALUATION ONLY**.
- Camera/instruction/robot state: white fill, dark gray border `#4B5563`.
- Rejection/termination: pale vermilion `#FCE2D8`, border `#D55E00`; stop octagon and explicit **STOP** text.
- Solid dark arrows: allowed runtime information/control flow. Dashed green arrows: read-only privileged observations for evaluation. Dotted gray arrows: recorded status/integrity observation. Never rely on color alone.
- Use a sans-serif typeface, 9–10 pt at the intended final printed size, 11 pt group headings, 0.8–1 pt strokes. Do not shrink a large canvas until labels become illegible. Aim for a 180-mm two-column width; adapt only after venue selection.
- Do not include model logos, decorative robots, performance percentages, a learned motor-controller box, an LLM planner, persistent memory, or an evaluator-to-policy feedback arrow.

## Figure 1 — Full MISE system architecture

### Canvas and groups

Recommended final size: **180 × 130 mm** (aspect ratio about 1.38:1). Use four horizontal bands: inputs, task/authorization, motion/online checks, and independent scoring. A dashed enclosing rectangle around the upper three bands is labeled **Execution path — no privileged dynamic object/contact input**. The lower band is outside that rectangle and labeled **Research scoring and integrity path — logically separate, same simulator process**.

Suggested normalized placement on a 1000 × 720 editing canvas (coordinates are layout instructions, not measured system geometry):

| ID | Exact box label | x, y | w, h | Style/group |
| --- | --- | --- | --- | --- |
| I1 | Command u: “Set the table.” | 30, 25 | 225, 50 | Input |
| I2 | Overhead RGB I: native 256 × 256 | 360, 25 | 260, 50 | Input |
| I3 | Robot joints + action history; calibrated robot/camera geometry | 690, 25 | 280, 65 | Input |
| P1 | Bounded rule-based parser + DAG validation | 30, 135 | 225, 70 | Deterministic |
| P2 | Validated task graph + registered executor order | 30, 245 | 225, 70 | Deterministic |
| L1 | Task-specific RGB/text progress classifier; ResNet-18 + pooled text; classes 0–6 | 360, 120 | 260, 100 | Learned |
| G1 | Fixed phase authorization: p = e OR p = c(C) | 355, 270 | 280, 80 | Deterministic diamond/rounded box |
| X1 | Reject / STOP further authorization; no wait-until-change loop | 710, 265 | 260, 80 | Stop |
| C1 | Deterministic camera-guided skills; robot-only IK + interpolated joint targets | 355, 395 | 280, 90 | Deterministic |
| V1 | Online endpoint checks; pick/handoff command records are not transfer certificates | 30, 395 | 255, 100 | Deterministic |
| R1 | Bounded recovery supervisor; finite registered corrections; attempt/time budgets | 30, 530 | 255, 85 | Deterministic |
| S1 | MuJoCo dual-arm scene; physics + cameras | 710, 410 | 260, 80 | Simulator/input |
| E1 | Independent physical predicates: placement + drawer/retrieval provenance + contact-sequence handoff | 335, 620 | 300, 85 | Evaluation only |
| E2 | Direct-object-write audit: four free-object qpos blocks around controller.advance | 690, 620 | 280, 85 | Evaluation only |
| O1 | Runner endpoint: controller done AND physical success AND no failure/integrity exception | 30, 640 | 255, 65 | Evaluation only |

If the proposed 720-high layout causes any text collision, increase band spacing or use a 180 × 145-mm canvas; do not delete qualifications to make the diagram fit. Recovery belongs inside the execution-path boundary, whereas E1/E2/O1 belong outside it; route group boundaries around the lower-left recovery box accordingly.

### Exact arrows and labels

| From → to | Label | Line/style |
| --- | --- | --- |
| I1 → P1 | supported instruction | Solid |
| P1 → P2 | validated nodes / prerequisite edges / registered signatures | Solid |
| I1 → L1 | command tokens | Solid |
| I2 → L1 | resize128 + normalization | Solid |
| L1 → G1 | predicted phase p; confidence logged, unused in rule | Solid blue |
| P2 → G1 | eligible phase e; completed IDs C | Solid |
| G1 → C1 | accept: prepare registered next phase | Solid |
| G1 → X1 | class0 or other unaccepted phase | Solid vermilion |
| I2 → C1 | calibrated RGB localization at preparation | Solid; routed outside classifier box |
| I3 → C1 | robot kinematics/joints/history | Solid |
| C1 → S1 | joint targets + gripper commands | Solid |
| S1 → I2 | rendered observation | Solid; perimeter route |
| S1 → I3 | robot joint observation only | Solid; do not label object state |
| C1 → V1 | registered phase trajectory finished (all segments) | Solid |
| I2 → V1 | endpoint image detections | Solid |
| V1 → P2 | accepted endpoint / recorded transition; update completed IDs | Solid |
| V1 → R1 | registered recoverable spoon/fork placement failure | Solid |
| I2 → R1 | current calibrated detections | Solid |
| R1 → C1 | selected predefined correction; no extra learned gate call | Solid |
| R1 → X1 | no admissible/untried candidate or exhausted budget | Solid vermilion |
| V1 → X1 | unsupported/nonrecoverable verification failure | Solid vermilion |
| S1 → E1 | privileged poses, velocities, contacts — read only | Dashed green |
| S1 → E2 | pre/post advance free-object qpos — read only | Dashed green |
| E1 → O1 | physical predicates / violations | Dashed green |
| E2 → O1 | detected forbidden write | Dashed green |
| C1 → O1 | controller completion/failure status | Dotted gray |

No arrows return from E1/E2/O1 to L1, P1/P2, G1, C1, V1, or R1. A score may be logged, but must not be drawn as control feedback. Online V1 does not receive privileged contact state. The “scene-validation” evaluator flags are declared configuration assumptions, not formal/hardware proof.

### Gate-rule inset

Place a compact footnote beneath G1 or in the legend:

`c(C) = max(C ∩ {1,…,6}) when nonempty; node7 excluded. Six calls per completed nominal episode; no call for parallel mug. WAIT0 terminates authorization, not a waiting loop.`

### Caption draft

**Figure 1. Information and authority boundaries in MISE.** The learned RGB/text classifier supplies a task-specific phase prediction to deterministic authorization. A bounded parser constructs the validated graph, and registered camera-guided skills produce motor commands. Online image checks and finite corrections remain separate from independent privileged physical scoring. Pick/handoff command records do not certify physical transfer, and the evaluator does not provide policy feedback. Independence is logical rather than a process-level security sandbox; neither graph validation nor fail-closed termination establishes formal safety.

### Traceability

Sources: `src/mise/planner.py` (`RuleBasedPlanner`, `validate_plan_graph`); `src/mise/full_task.py` (`validate_full_plan`, `_prepare_step`, `_verify_step`, `advance`, default recovery registry); `src/mise/learning/vla_planner.py`; `src/mise/learning/vla_runtime.py`; `src/mise/full_vision.py`; `src/mise/supervisor.py`; `src/mise/evaluation.py`; `scripts/run_vla_closed_loop_50.py`; `eval/research/vla_closed_loop_50_protocol.yaml` (`authorization`, `integrity`, model input definitions). Machine-readable source hashes/selectors are in `paper/drawio-specifications-v0.2.provenance.json`.

## Figure 2 — Validated task DAG and execution structure

### Canvas and panel layout

Recommended final size: **180 × 120 mm** (aspect ratio 1.5:1). Panel (a), upper 60%, is the goal-only dependency graph. Panel (b), lower left, is a non-time-scaled execution swimlane. Panel (c), lower right, is the fixed authorization rule. Keep dependency edges visually distinct from schedule arrows. This is specifically the parsed graph for **“Set the table.”**; the explicit sequential command is not the same graph.

### Panel (a): exact nodes and edges

Use three light-gray swimlane groups: arm A, both arms, arm B. All task nodes have deterministic amber outlines; none is blue/learned. Keep independent nodes visible rather than forcing them into a false chain.

| Node | Exact label | Arm group | Suggested placement |
| --- | --- | --- | --- |
| 1 | Open drawer | A | Upper left |
| 2 | Place plate — table center | A | Independent box above middle |
| 3 | Retrieve spoon — held by A | A | Right of1 |
| 4 | Handoff spoon — A → B | Both | Center, after3 |
| 5 | Place spoon — table right | B | Right of4 |
| 6 | Place fork — table left | A | Below3, branched from1 |
| 7 | Place mug — upper right | B | Independent box below5 |

Draw **only four solid dependency arrows**: `1→3`, `3→4`, `4→5`, `1→6`. Label edges “prerequisite” once in the legend, rather than adding distracting text to every edge. Nodes2 and7 have no dependency edge in this goal-only graph. Node4 reserves both arms. Do not add `1→2→3→4→5→6→7`, `2→3`, or `5→6` as graph prerequisites.

Surround nodes1 and7 with a dashed outline/bracket labeled **Registered parallel group: 1 ∥ 7**. This bracket is not a dependency arrow and does not claim arbitrary parallel scheduling.

### Panel (b): implemented schedule, not elapsed time

Six equal-width columns labeled **preparation phases1–6**, two rows labeled arm A and arm B:

| Preparation phase | Arm A row | Arm B row | Learned prediction in clean study |
| --- | --- | --- | --- |
| 1 | drawer node1 | mug node7 | 1 → accepted as eligible |
| 2 | plate node2 | registered hold/idle | 1 → accepted as completed progress |
| 3 | spoon retrieval node3 | registered hold/idle | 2 → accepted as completed progress |
| 4 | donor half of handoff node4 | receiver half of handoff node4 | 3 → accepted as completed progress |
| 5 | registered hold/idle | spoon placement node5 | 5 → accepted as eligible |
| 6 | fork placement node6 | deterministic parking | 5 → accepted as completed progress |

Put the observation/prediction row below the schedule in blue, but keep all motion cells amber. Label this blue row **Observed clean-study prediction sequence, not a DAG edge**. Use thin dashed horizontal order arrows between columns; label the panel **Registered order (not to time scale): (1 ∥ 7), 2, 3, 4, 5, 6**. The widths must not imply measured relative duration. If the observed predictions make the panel crowded, replace that row with a small labeled list in panel(c); do not omit the difference between phase and prediction.

### Panel (c): authorization inset

Inputs: `prediction p`, `eligible phase e`, `completed IDs C`.

Decision box: **Accept if p = e or p = max(C ∩ {1,…,6})** (second branch only when the intersection is nonempty).

Accepted arrow → **Graph/executor supplies registered successor**.

Rejected arrow → **STOP: WAIT0 or any other phase**.

Footnote: **No gate call for node7; confidence is not a threshold; no additional gate during recovery.**

### Caption draft

**Figure 2. Task prerequisites, registered execution, and learned authorization are different structures.** (a) The goal-only table-setting DAG contains seven nodes and four prerequisite edges; plate and mug nodes are independent. (b) The specialized controller executes drawer/mug in its registered parallel group followed by phases2–6, with B parking during fork execution. Column widths are schematic, not measured durations. (c) The fixed gate accepts an eligible-phase or completed-progress prediction; the latter does not mean exact next-skill classification. The diagram does not claim general online DAG scheduling or collision-free arbitrary parallelism.

### Traceability and recreation checklist

Sources: `src/mise/planner.py:223–238`; `src/mise/full_task.py` (`_SIGNATURES`, `validate_full_plan`, `_parallel_segments`, `_prepare_step`, `advance`); `eval/research/vla_closed_loop_50_protocol.yaml` (`authorization`); `artifacts/research/vla_closed_loop_50_episodes/seed_9001_vla_2026.json` (`result.completed_steps`, `result.decisions`).

- Check exact four dependency edges and independence of2/7 before export.
- Confirm arm assignments and the dual-arm handoff cell.
- Count seven task nodes but six preparation/gate phases.
- Confirm latest-completed excludes7 and uses maximum eligible numeric ID.
- Keep schedule arrows dashed and graph arrows solid.
- Keep the independent physical evaluator in Figure1, not as a hidden prerequisite source for this DAG.
- Export only after checking text at final print width; retain editable source for journal reflow.
