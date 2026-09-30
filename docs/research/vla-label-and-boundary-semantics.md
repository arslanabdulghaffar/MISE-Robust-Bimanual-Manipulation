# Exact VLA label, runtime input and boundary semantics

Read-only code/log audit, 2026-09-30; baseline `197c9683b9524186e460f618b81f9af82d739288`. Addresses authoritative reviewer W3–W6 and the scene-cue clarification in W8, as preserved in the [verbatim review](independent-review-authoritative-items.md). No model inference or new episode was run. “VLA” retains the repository's historical name for a task-specific RGB/text classifier, not a general-purpose vision–language model or learned motor policy.

## Definitions and actual sampling order

For source trajectory r, let t=t(r,k) denote simulator time of recorded observation k. The collector first calls `controller.advance()` to select an action and update controller bookkeeping, then samples `env.observe()` and `active_step.id`, and **only then** applies the selected action with `env.step(action)`. Terminal/failed advances break before recording. Thus x_t is pre-action overhead RGB, a_t is the active registered step ID after controller advancement, and the separately saved `task.phase` string names a motion segment. These are distinct variables. The image is not a future outcome of the action selected at t.

Sources: [`collect_episode`](../../scripts/collect_full_task_data.py), especially the `advance → observe/step_ids/phases → env.step` ordering; [`read_records`](../../src/mise/learning/full_task_data.py), which retains successful source episodes; [`build_vla_planner_dataset.py`](../../scripts/build_vla_planner_dataset.py), which reads **`task.step_id`**, not `task.phase`, contacts or independent physical labels.

| Symbol | Definition and authority |
| --- | --- |
| x_t | Overhead RGB from the simulator at observation time; source dataset images and runtime native RGB have separately documented storage/preprocessing. |
| c_t | Sampled catalog instruction in training; exactly `Set the table.` at every frozen Phase-4 runtime call. |
| a_t | Active registered controller phase (`active_step.id`); six execution-phase values 1…6 appear in this dataset. |
| y_t | Supervised command-conditioned target constructed from a_t and command kind, defined below. Not an independent physical completion label. |
| C_t | `controller.completed_steps`, a list written after online endpoint checks or registered commanded transitions. Can include parallel mug node7. |
| l_t | `max(C_t ∩ {1,…,6})`, or undefined for an empty set: **latest completed execution ID in controller bookkeeping**. |
| e_t | The already scheduled `active_step.id` at a preparation boundary, after graph/order validation and controller advancement. “Eligible” here is structural/executor eligibility, not a physical feasibility certificate. |
| n_t | The registered phase that will execute next if authorization succeeds; at these boundaries n_t=e_t. It is not computed from the network's predicted class. |
| P_t | Vector of independently evaluated instantaneous and historical physical predicates, including grasp/contact history and placement stability. Not supplied to the learned classifier. |
| Latest physically/visually completed phase | Must name a predicate and time interval. There is **no separately computed, general scalar with this meaning in the classifier label or acceptance rule**. Online visual completion, command completion and independent physical certification must not be substituted for one another. |

At a transition, `advance()` can recursively switch to a new active step before a new physical action has occurred. An image showing the preceding manipulation can therefore be paired with the new active-step label. Sampling every tenth recorded observation does not guarantee that every exact transition frame is represented. Labels describe controller state, not an explicit annotation of “latest physically completed phase,” “next action that ought to be executed,” or a physically valid prerequisite set.

## Exact supervised construction

Let F be the builder's five full-task phrases, and C_j its phase-specific phrase set for phase j. For each retained image with a_t∈{1,…,6}, the builder creates three dependent image-command records:

\[
y_t(c)=\begin{cases}
a_t,&c\in F\quad\text{(`full_task')},\\
a_t,&c\in C_{a_t}\quad\text{(`matching_skill')},\\
0,&c\in C_j,\;j\ne a_t\quad\text{(one sampled `blocked_skill')}.\end{cases}
\]

Each record saves `source_phase=a_t`; the blocked record additionally saves `requested_phase=j`. The incompatible j is sampled among the other five phases. This equation describes the actual closed-catalog construction, not a total semantic function for arbitrary language. Targets are derived from successful trajectories and active IDs; no physical-failure examples are thereby created. The builder's informal comments about “next phase” do not change this implemented target.

The same image is used with two positive labels a_t and a blocked label0 under different commands. Frame/image-command records are dependent within trajectories. A properly trained image-only ablation must disclose that removing the command makes some original training records observationally identical with conflicting labels; this is not evidence that language is necessary for the fixed-command runtime task.

## Runtime authorization rule

At boundary b, the frozen runtime yields

\[
p_b=\arg\max_{j\in\{0,\ldots,6\}} f_\theta(x_{t_b},c_{t_b})_j,
\quad L_b=\{e_b\}\cup\bigl(\{l_b\}\text{ if defined}\bigr),
\quad A_b=\mathbf1[p_b\in L_b].
\]

If p_b=e_b the route is `eligible_phase`; otherwise if p_b=l_b it is `completed_phase_progress`. Every other class, including0, rejects. Acceptance calls `_prepare_step()` on the existing active step; it does not set `active_step` to p_b. Recovery reschedules deterministic motion segments without inserting additional learned authorization calls. Sources: [`FullTaskController.advance`](../../src/mise/full_task.py), [`gate_semantics`](../../scripts/vla_closed_loop_support.py), [`TorchVLAPlanner.predict`](../../src/mise/learning/vla_runtime.py).

The `completed_phase_progress` name describes an **acceptance route**, not a separately trained “completed progress” output head. Agreement with l_b is useful to the registered tolerance rule but is not correct next-skill classification when p_b≠e_b. Expected phase, completed IDs and the legal set are used after prediction; they are not network inputs.

## Two-route rule: development history versus later protocol freezes

The tracked history supports a pre-evaluation freeze for the later research studies, but **does not establish that this rule was chosen before all initial model development or exploratory inference**. The earliest committed gate, original dataset builder, classifier, training script and VLA-guided evaluator arrived together; the repository does not preserve their within-development ordering. Commit timestamps below are provenance records, not independent timestamps for every local training or evaluation action.

| Recorded commit / UTC time | What is inspectable | What may be concluded |
| --- | --- | --- |
| `d4a6ee2dd73774b54f39e9eebd88aff6d42bbb5a`, 2026-09-16 04:15:06 | `git show` adds `step_authorizer`, both acceptance routes, the completed-ID maximum, canonical command and fail-on-mismatch behavior to `FullTaskController`; the same commit introduces original VLA dataset/training/runtime/evaluation files. | Both routes existed by this commit. Their choice relative to the **first exploratory model's development or observed predictions is historically unresolved**; no globally preregistered design claim is justified. |
| `1edc841aafc74309c9201e88f2e84a1ee4815aa6`, 2026-09-16 12:38:48 | Subsequent `full_task.py` change adjusts physical mug release/settling only. | It does not alter either gate route. This is the last tracked controller change before the verified baseline. |
| `34e00840cabb73c7402631ddbd66b32210e350fe`, 2026-09-28 14:14:02 | Corrected [five-seed training protocol](../../eval/research/vla_reproducibility_five_seed_protocol.yaml) freezes training after implementation correction `59403dc`; results and selected checkpoints are later archived in `6a88fdd` and `f46773a`. | The already implemented rule predates this corrected five-fit research phase. This does not erase prior use of the original test split. |
| `e3fdb1e99feaf3c88f15d7c005c044c08f0e8389`, 2026-09-29 03:30:34 | [Phase-4 protocol](../../eval/research/vla_closed_loop_50_protocol.yaml) explicitly freezes `eligible OR latest_completed`, exact source/checkpoint hashes, canonical command and stop semantics. Completed study archived at `8e8de5e`, 2026-09-29 04:51:11. | The two-route rule is not a post-hoc accommodation to the 350-episode Phase-4 outcomes. It is a pre-existing design frozen for that study. |
| `9a077ac`, 2026-09-29 15:30:40 | [Phase-5 protocol](../../eval/research/vla_closed_loop_contrast_protocol.yaml) freezes the subsequent one-checkpoint gate-only contrast study; completion is archived at `c8e921a`, 15:59:00. | The contrast comparison inherits the same rule; it does not supply evidence about why the rule was initially chosen. |

Reproduction of this history is read-only: inspect `git log -- src/mise/full_task.py`, `git show d4a6ee2 -- src/mise/full_task.py`, `git show 1edc841 -- src/mise/full_task.py`, and the two study protocols at their freeze commits. Manuscript wording should say **“pre-existing two-route rule, frozen before the matched study”**, not “selected independently of all model development.”

## The six clean boundaries

The physical descriptions below refer to the saved successful **seed9001/model2026** visualization and controller timeline, not a claim that all 50 environments had certified transfer. Each row's “target interpretation” is the active-label construction **if that boundary observation were sampled by the training collector**; these saved evaluation frames are not asserted to be labeled training examples. Source: [manifest](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json), frozen decision JSONs and `_verify_step` in the controller.

| Boundary / time (simulation s) | Physical/image context before next motion | Training-target interpretation under canonical text | e_b | C_b; l_b | Observed p_b | Authorization route |
| --- | --- | --- | --- | --- | --- | --- |
| Before drawer/mug;0.6 | Initial settled scene, drawer closed, objects at source positions | Active phase1, not completed drawer | 1 | []; undefined | 1 | eligible |
| Before plate;21.5 | Drawer/mug parallel routine finished; online drawer travel and mug goal checks passed | Active phase2 even though image depicts prior routine's result | 2 | [1,7];1 | 1 | completed-progress |
| Before retrieval;40.5 | Plate placement routine finished; online plate check passed | Active phase3, not a target independently labeled “plate complete” | 3 | [1,7,2];2 | 2 | completed-progress |
| Before handoff;68.5 | Spoon presentation routine ended; arms positioned for transfer | Active phase4; prior ID3 records commanded presentation, not verified physical grasp | 4 | [1,7,2,3];3 | 3 | completed-progress |
| Before spoon placement;84.0 | Receiver-retention routine ended | Active phase5; ID4 records commanded transfer, not independent certification | 5 | [1,7,2,3,4];4 | 5 | eligible |
| Before fork;109.0 | Spoon placement/recovery finished with camera goal/alignment check | Active phase6; image reflects the prior placement result | 6 | [1,7,2,3,4,5];5 | 5 | completed-progress |

Online verification is heterogeneous: drawer travel and object goal/alignment checks inspect camera detections; spoon pick records `presented`, and handoff records `A_to_B_commanded`. Those two transition records are not contact certification. Independent handoff evaluation requires the unsupported A→both→B contact sequence and retention dwell. Its completion flag is latched: a historical certificate alone does not prove that B still holds the spoon at a later boundary. Current physical validity must retain current contact/support predicates as well as history. See [`TaskEvaluator`](../../src/mise/evaluation.py) and [evaluator configuration](../../configs/full_evaluator.yaml).

## Exact six-call runtime input table

Call numbers below are one-based; frozen `decision_index` is zero-based. All native input images are rendered from `env.render("top")` at the listed boundary, then preprocessed by the frozen runtime to128×128 RGB with bilinear resizing and ImageNet normalization. The separately archived768×768 visualization is **not** the model input. File names below are relative to the seed9001/model2026 visualization directory.

| Call (decision_index) | Eligible phase | Native RGB source,256×256 | Exact text | Prediction | Outcome |
| --- | --- | --- | --- | --- | --- |
| 1 (0) | 1 | `01_drawer_mug_start_gate256.png` | `Set the table.` | 1 | Accept eligible; prepare phase1 |
| 2 (1) | 2 | `02_plate_start_after_drawer_mug_gate256.png` | `Set the table.` | 1 | Accept completed-progress; prepare phase2 |
| 3 (2) | 3 | `03_retrieval_start_after_plate_gate256.png` | `Set the table.` | 2 | Accept completed-progress; prepare phase3 |
| 4 (3) | 4 | `04_handoff_start_after_retrieval_gate256.png` | `Set the table.` | 3 | Accept completed-progress; prepare phase4 |
| 5 (4) | 5 | `05_spoon_placement_start_after_handoff_gate256.png` | `Set the table.` | 5 | Accept eligible; prepare phase5 |
| 6 (5) | 6 | `06_fork_start_after_spoon_placement_gate256.png` | `Set the table.` | 5 | Accept completed-progress; prepare phase6 |

Code verification: [`run_vla_closed_loop_50.py`](../../scripts/run_vla_closed_loop_50.py) defines `COMMAND = "Set the table."` and passes it to every `policy.predict(raw, COMMAND)`; [`evaluate_vla_guided_full_task.py`](../../scripts/evaluate_vla_guided_full_task.py) likewise supplies the canonical full command, not scheduler-generated skill text. Read-only reinspection of the 250 saved learned-variant episodes found 1,500 decisions with that exact text; every episode has predictions `(1,1,2,3,5,5)` and routes `(eligible,completed,completed,completed,eligible,completed)`. Thus 500 eligible-route and1,000 completed-progress-route calls were accepted. This is a log-invariant audit, not a new inference experiment. The separate structural-oracle control predicts the eligible ID; it is not a sixth learned model.

## Existing labeled transition images: inventory for the requested plate

The saved seed9001 boundary images above have runtime predictions and bookkeeping, **not supervised training targets**. For an actual labeled-image illustration, the committed fresh-holdout seed8001 records use the same active-phase target construction and provide the nearest retained images on each side of all five inter-phase transitions. Seed8001 is the first registered fresh-holdout source seed; selecting it here illustrates the labeling rule, not performance or representativeness of all trajectories. These are held-out examples of the training objective, not newly added training data.

Source: [fresh-holdout records](../../data/vla_planner_fresh_holdout_v1/records.jsonl), SHA-256 `7eae270a74a9a2accd1bab4c9f6c0be02cc812ef19fdac6cdd293652039fd1d5`, and [frozen source/transformation protocol](../../eval/research/vla_fresh_holdout_protocol.yaml). The `frame` field indexes recorded observations, not gate-call number or simulator integration step. Retained frames are ten recorded observations apart; they bracket the **sampled active-ID change**, not necessarily the exact transition instant. Commands below are transcribed from the actual `full_task` records, without replacing them by a canonical phrase.

| Active-label transition | Last retained image / true record target / exact text | First retained image / true record target / exact text |
| --- | --- | --- |
| 1 → 2 | [test_8001_00200.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00200.jpg); `source_phase=label=1`; `Please set the table.` | [test_8001_00210.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00210.jpg); `source_phase=label=2`; `Prepare the table setting.` |
| 2 → 3 | [test_8001_00390.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00390.jpg); `source_phase=label=2`; `Prepare the table setting.` | [test_8001_00400.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00400.jpg); `source_phase=label=3`; `Set the table.` |
| 3 → 4 | [test_8001_00670.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00670.jpg); `source_phase=label=3`; `Prepare the table setting.` | [test_8001_00680.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00680.jpg); `source_phase=label=4`; `Set the table.` |
| 4 → 5 | [test_8001_00830.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00830.jpg); `source_phase=label=4`; `Arrange the table for one person.` | [test_8001_00840.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00840.jpg); `source_phase=label=5`; `Please set the table.` |
| 5 → 6 | [test_8001_01080.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_01080.jpg); `source_phase=label=5`; `Complete the table setting.` | [test_8001_01090.jpg](../../data/vla_planner_fresh_holdout_v1/images/test_8001_01090.jpg); `source_phase=label=6`; `Arrange the table for one person.` |

The initial [frame00000](../../data/vla_planner_fresh_holdout_v1/images/test_8001_00000.jpg) is labeled1 with `Please set the table.`; there is no preceding completed phase. The final retained [frame01370](../../data/vla_planner_fresh_holdout_v1/images/test_8001_01370.jpg) remains labeled6 with `Complete the table setting.`; class0 is not a “task finished” label. All ten transition JPEGs were visually inspected in this planning audit. Nearby images can look similar across an active-ID change, consistent with the timing definition; this observation is not a quantified ambiguity rate or a new accuracy test.

**Remaining W3 presentation task:** assemble a labeled before/after plate from these existing files, keeping targets, commands and sampling scope explicit, and align it with the separate six-call runtime illustration. No publication figure, source image or result was changed here. New simulation, training or inference is unnecessary for that figure assembly. Do not put hypothetical targets on seed9001 evaluation frames or label these success-conditioned illustrations as failed-state coverage.

## Scene colors, markers and model exposure (W8)

The conspicuous colors are part of the rendered simulation, not labels added to the publication screenshot. Their implemented roles are inspectable:

| Visible cue | Role and source | Exposure and boundary on interpretation |
| --- | --- | --- |
| Cyan arm A and lavender arm B | [`build_scene.py`](../../scripts/build_scene.py) recolors selected arm visual materials to `(0.45,0.83,0.89,1)` and `(0.64,0.58,0.94,1)`. | Visible in overhead RGB and hence available to the classifier. Colors identify arm appearance; they are not a text phase-ID overlay. Arm pose can still provide an easy schedule-correlated cue. |
| Red spoon handle, green fork handle, off-white plate, blue mug | [`build_full_scene.py`](../../scripts/build_full_scene.py) sets spoon/fork/plate colors; [`build_contact_scene.py`](../../scripts/build_contact_scene.py) sets the blue mug. [`full_vision.py`](../../src/mise/full_vision.py) explicitly calls these deliberate visual fiducials and uses channel-threshold segmentation for deterministic localization. Utensil heads remain metallic. | These object colors enter stored top-camera JPEGs and raw runtime gate RGB. They support the deterministic perception baseline; no general object-recognition claim follows. |
| Yellow drawer handle and gold tabletop goal discs | Full-scene construction colors the handle and installs four fixed `goal_*` sites; a passive mug-goal site is also retained from contact-scene construction. Goal sites mark intended locations and have no collision/attachment behavior. | They are visible in the saved native gate images. Goal sites use fixed locations/colors rather than phase-dependent status changes. Their presence is not a proof that an object reached its goal. |
| Green bottle at the workspace edge | Base-scene construction creates the bottle; contact-scene construction retains it at the contextual position `(-0.4,-0.3,0.91)` m. | It is a contextual scene object, not another evaluated table-setting target or a phase-status indicator. Its fixed appearance contributes to the narrow scene distribution. |

The full-task scene chooses goal-disc colors to avoid the four object-fiducial colors; handle localization additionally uses a calibrated spatial region. This documents the intended segmentation separation, not a new quantitative test of every possible false detection. [`BimanualTableEnv.render`](../../src/mise/sim.py) renders the scene; [`TorchVLAPlanner._image`](../../src/mise/learning/vla_runtime.py) resizes and normalizes the resulting array without masking out these colors or goal sites. Publication annotations are not inserted by that runtime path. The [native call-3 image](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/03_retrieval_start_after_plate_gate256.png) directly shows the scene cues at model-input resolution.

**Dependence is untested:** the frozen record contains no marker-removal, object-color permutation, arm-appearance randomization or pose-versus-object-state diagnostic that isolates how the learned classifier uses these cues. Whole-image contrast and image swaps do not answer that question. Exact image-hash separation rules out exact duplicate bytes only; neither that audit nor the visible cue design proves label leakage, absence of shortcuts, or broad visual generalization. Manuscript clarification can resolve what the colors/markers are and that they enter the model. Establishing invariance to them would require a separately authorized, controlled study; until then cue dependence and narrow scene diversity remain limitations. The useful-veto proposal does not silently substitute for such a cue-dependence test.

## WAIT/BLOCKED and language limits

In training/offline evaluation, class0 denotes a sampled phase-command mismatch under the active-ID labeling rule. At runtime it means **no authorization**. A class0 output stops the current runner; it is not an implemented wait-and-observe loop, a learned physical-failure diagnosis, or a recovery instruction. Existing clean episodes have no learned rejection; strong-contrast Phase5 rejects class2 at phase4 rather than class0. Those observations do not validate class0 as a physical invalid-state detector.

[`vla_planner.py`](../../src/mise/learning/vla_planner.py) lowercases and regex-tokenizes text, maps words through a fixed vocabulary with PAD/UNK, truncates to24tokens, learns token embeddings, masks padding and mean-pools the remaining embeddings before a text projection. It uses no positional encoding or order-sensitive text recurrence/attention. The mean is invariant to permutations of the **retained token multiset** (apart from floating-point reduction effects). Truncation can change the retained multiset for long reordered inputs, and distinct unknown words collapse to UNK. This architecture cannot support an unrestricted claim about word order, compositional instructions or general language understanding. ResNet18 visual features and this text representation feed a seven-class head; low-level motor control remains deterministic.

## Schedule-specific DAG scope note

The canonical graph has seven symbolic nodes, with prerequisite edges1→3,3→4,4→5 and1→6. The registered execution schedule is `(1 ∥ 7),2,3,4,5,6`. Independent mug node7 runs with drawer node1 and has no separate learned call. There are six execution phases and, **if all boundaries are reached**, six learned authorizations; early failure/rejection can yield fewer. Motion segments, seven symbolic nodes and six phases must not be used interchangeably.

The numeric maximum over completed IDs1…6 is meaningful only for this monotonic registered phase order. It does not represent a general partial-order frontier, arbitrary branch completion, recovery rollback or concurrent-task progress. `validate_full_plan` checks compatibility with a specialized supported schedule, not general task-and-motion feasibility. Proposed Methods/Limitations wording:

> Authorization compares the predicted class with the scheduled phase or the largest completed execution-phase ID, excluding the parallel mug node. This summary is specific to the registered monotonic schedule. Completed IDs reflect online controller bookkeeping; they do not replace independent physical certification, and the rule is not a general arbitrary-DAG progress operator.

No frozen code, label file, manuscript or figure has been changed to enforce these clarifications. Their purpose is to state the implemented behavior precisely before a future revision.
