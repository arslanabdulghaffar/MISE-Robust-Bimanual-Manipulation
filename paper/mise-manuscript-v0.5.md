# MISE: A Simulation Study of Constrained Vision–Language Progress Gating for Bimanual Manipulation

Author-review draft v0.5. Experimental evidence frozen at `16166b661d4d593e43d005cb24e2e7f35fc6487f`; prepared 2026-10-04. No new scientific experiments or statistical estimators were executed for this draft. This is not a submission-formatted or author-approved publication.

[AUTHOR REVIEW GAP: supply author names, order, affiliations, and corresponding-author details.]

## Abstract

Language-conditioned manipulation requires distinguishing recognition of task progress from physical prerequisites, execution authority, and actual completion. We examine these distinctions in MISE, a simulation-only bimanual table-setting system. A task-specific vision–language progress gate operates above a validated task directed acyclic graph and deterministic camera-guided manipulation; online verification, bounded deterministic recovery, and independent physics-based scoring retain separate responsibilities. Corrected training across five frozen checkpoints yielded 97.3333% mean classification accuracy on 24 fresh, success-conditioned trajectories. Nevertheless, the ungated executor, structural control, and five learned gates all completed the same 47 of 50 clean matched environments, demonstrating no incremental completion benefit. Experiment A tested physically valid and invalid boundary states. Every learned checkpoint accepted all observed states, including 49 invalid drawer-prerequisite states; a deterministic camera monitor accepted 50/50 valid states and rejected 49/49 invalid states. Three missing records prevented the registered primary inference. In Experiment B, all five checkpoints completed 30/30 clean and moderate-contrast episodes but 0/30 strong-contrast episodes when only gate images were altered. All ten registered gated comparisons were complete despite one missing ungated control; strong-minus-clean effects were −100 percentage points, with nominal paired-score intervals [−100, −77.2973] and Holm-adjusted p = 1.86265 × 10⁻⁸. Rejection locations and classes differed across checkpoints. Separately, historical bounded recovery increased completion from 15/100 to 96/100 in its matched task-specific comparison. Together, the evidence shows that accurate progress classification can coexist with absent useful invalid-state discrimination and harmful visual vetoes. The contribution is an auditable decomposition and controlled empirical analysis, not a general learned controller, safety certificate, or real-robot validation.

## Keywords

Vision–language progress estimation; constrained authorization; bimanual manipulation; physical verification; deterministic recovery; simulation evaluation.

## 1. Introduction

Language-guided robotic manipulation connects an instruction to a sequence of physical interactions. Recent systems assign learned models substantially different responsibilities within that connection: generating motor actions, grounding a high-level skill, constructing a program, or monitoring whether execution remains consistent with a plan. RT-2 and OpenVLA learn action generation, whereas SayCan combines linguistic preferences with skill affordances and DoReMi monitors plan–execution alignment. These distinctions matter when interpreting success. A model that recognizes the stage of a task has not necessarily assessed whether a grasp is secure, whether a physical prerequisite remains satisfied, or whether the next movement should proceed. An architecture can combine all these functions while still requiring separate evidence for each. [Brohan et al., 2023](#r01), [Kim et al., 2025](#r02), [Ahn et al., 2023](#r07), [Guo et al., 2024](#r14).

The difference between deciding what should happen and realizing it physically becomes especially visible in bimanual manipulation. A spoon can reach a destination without completing the specified arm-to-arm transfer. Conversely, a controller can finish a transfer routine without maintaining receiver contact long enough to satisfy a physical retention predicate. Learned bimanual systems such as ACT/ALOHA, Mobile ALOHA, and RDT-1B address motor coordination directly. This paper studies a narrower arrangement: two simulated arms execute registered deterministic skills, and a learned classifier can permit or stop their scheduled progression. The separation allows us to ask which observed capability belongs to learning, which belongs to the executor, and which is established only by independent scoring. [Zhao et al., 2023](#r04), [Fu et al., 2025](#r05), [Liu et al., 2025](#r06); [E01–E06](revision_v05/evidence_master_map.md#e01).

Constrained hybrid execution makes that allocation inspectable. In MISE, a bounded parser supplies a directed acyclic graph (DAG), structural checks validate the registered task, and a fixed authorization rule interprets a seven-class vision–language prediction. The graph and executor already specify the next eligible phase; the classifier does not invent it. Camera-guided skills then produce joint targets and gripper commands. Online checks may invoke a finite deterministic recovery registry, while an independent evaluator measures placements, retrieval, and contact-history requirements. Calling the complete system a learned policy would obscure these interfaces and wrongly attribute motor competence and corrective behavior to the progress classifier. [E01](revision_v05/evidence_master_map.md#e01), [E03](revision_v05/evidence_master_map.md#e03), [E05–E07](revision_v05/evidence_master_map.md#e05).

This architecture also exposes a demanding question about utility. If a gate only authorizes the unchanged deterministic continuation or terminates it, then successful ungated trajectories already contain the physical actions needed for completion. Under the matched deterministic conditions studied here, a permission-only gate cannot manufacture an additional successful trajectory. It might instead prevent an inappropriate continuation, but that is a monitoring claim requiring invalid-state evidence, not a conclusion from clean completion. The relevant evaluation must therefore test beneficial as well as harmful vetoes. Reporting only successful gated demonstrations leaves both the value and the cost of the learned decision unresolved. [E17](revision_v05/evidence_master_map.md#e17), [E19–E24](revision_v05/evidence_master_map.md#e19).

Progress supervision does not automatically provide such monitoring. MISE's labels are derived from an active controller phase and a bounded command catalog. They identify the controller's operational stage, or a command–phase mismatch, rather than independently annotated physical prerequisites. Images and labels can straddle a transition because bookkeeping advances before the selected action is applied. Moreover, the authorization rule accepts either the eligible phase or the largest completed execution-phase ID. The latter route tolerates an image that reflects earlier progress, but completion history is not continuously revalidated by that rule. A later disturbance can therefore invalidate a physical prerequisite while leaving both the completion record and a legally accepted prediction unchanged. This is an interface-level possibility that the experiments examine, not an assertion about unobserved neural representations. [E03](revision_v05/evidence_master_map.md#e03), [E20](revision_v05/evidence_master_map.md#e20).

Offline evaluation introduces another distinction. Many image–command records may originate from a small number of successful trajectories. A high record-weighted average on that population does not directly measure the classifier at the few preparation boundaries where an incorrect veto terminates execution. It also does not measure the executor's contact dynamics or recovery efficacy. Our corrected five-checkpoint evaluation retains trajectory-level splits and fresh source accounting, while subsequent studies query the frozen models in matched physical environments and deliberately altered states. The analysis keeps model-fitting variability, trajectory uncertainty, and environment-level paired outcomes separate. No multiplication of record accuracy into a hypothetical task-success probability is used. [E04](revision_v05/evidence_master_map.md#e04), [E14–E17](revision_v05/evidence_master_map.md#e14).

The two final interventions provide complementary evidence. Experiment A asks whether actual physical invalidity causes useful learned rejection. At the drawer prerequisite, every learned model accepted all observed valid and invalid states, while a deterministic camera check separated them. Experiment B changes only the learned gate's image contrast, leaving controller perception and execution unchanged. Every frozen checkpoint then changes from complete clean and moderate success to complete strong-condition failure in its matched sample. Thus, states with lost physical prerequisites can remain authorized, whereas a gate-only appearance change in otherwise matched execution can stop the task. The endpoint replicates across the fixed panel, but the rejected phases and predicted classes do not follow one universal mechanism. [E20](revision_v05/evidence_master_map.md#e20), [E23–E24](revision_v05/evidence_master_map.md#e23).

Negative outcomes are not peripheral to this account. The clean comparison demonstrates no success advantage from the learned gate; the invalid-state study demonstrates no useful learned discrimination; and a separate dwell intervention does not confirm an improvement in handoff certification. Historical recovery nevertheless has a large observed task-specific benefit relative to disabled recovery and blind repetition. These findings can coexist because classification, authorization, physical execution, monitoring, and correction are different capabilities. The paper accordingly treats recovery as a separate deterministic system component rather than an explanation for a learned-gate advantage that was not observed. [E08–E13](revision_v05/evidence_master_map.md#e08), [E17](revision_v05/evidence_master_map.md#e17), [E20–E21](revision_v05/evidence_master_map.md#e20).

Our central organizing hypothesis is that, within this bounded task, accurate progress classification and legal symbolic authorization are insufficient to establish physical-prerequisite monitoring or dependable physical completion. This is a retrospective synthesis of the finished evidence, not a newly claimed preregistration of the research sequence. Individual prospective freezes, later uncertainty analyses, and operational amendments retain their actual chronology. In particular, Experiment A's missing-state gate withholds its primary inference, and Experiment B's complete gated analysis depends on a disclosed post-interruption completeness amendment. Preserving those qualifications is part of making the empirical claim auditable. [E19](revision_v05/evidence_master_map.md#e19), [E22](revision_v05/evidence_master_map.md#e22), [E28](revision_v05/evidence_master_map.md#e28).

The resulting research question is: **when a task-specific vision–language progress gate is attached to a constrained deterministic bimanual executor, does it distinguish physical validity from task progress, and how do its authorization decisions affect completion under nominal and targeted visual conditions?** We address that question through five contributions:

1. An auditable hybrid architecture separating learned progress inference, constrained authorization, a validated task DAG, deterministic manipulation, online verification, bounded recovery, and independent physical evaluation. Its contribution is the implemented separation of responsibilities, not a new general planning or motor-control algorithm. [E01–E07](revision_v05/evidence_master_map.md#e01).
2. A traceable evaluation framework that distinguishes offline classification, boundary authorization, pre-continuation physical validity, task completion, recovery, and robustness, while preserving their different populations and uncertainty units. [E14–E24](revision_v05/evidence_master_map.md#e14).
3. Controlled observed-state evidence that high progress-classification accuracy does not imply useful physical-prerequisite discrimination: all five learned checkpoints accept visibly invalid drawer states that the applicable deterministic monitor rejects. Missing primary inference and B5 observability limits remain explicit. [E19–E21](revision_v05/evidence_master_map.md#e19).
4. Complete five-checkpoint gated evidence of strong-contrast authorization failure, with all ten registered paired comparisons and checkpoint-specific rejection mechanisms reported rather than selecting a favorable or unfavorable model. [E22–E24](revision_v05/evidence_master_map.md#e22).
5. A bounded recovery and physical-failure analysis showing the benefits of registered corrections, the limits of joint physical perturbations, and the distinction between a predictive handoff diagnostic and an unconfirmed corrective intervention. [E08–E13](revision_v05/evidence_master_map.md#e08).

## 2. Related Work

### 2.1. Vision–language manipulation and instruction following

SayCan grounds language-model skill selection in learned affordances, while Inner Monologue incorporates execution-related feedback into language-conditioned planning. Code as Policies instead generates programs composing perception and control interfaces. These systems already connect linguistic reasoning to executable behavior; combining text, feedback, and robot skills is not itself MISE's novelty. MISE restricts language processing more sharply: a bounded parser handles the registered task, and a compact classifier receives the same full-task command at runtime. It cannot be credited with the open-ended planning authority exercised by these approaches. [Ahn et al., 2023](#r07), [Huang et al., 2023a](#r08), [Liang et al., 2023](#r09).

VoxPoser composes spatial value maps from language for manipulation planning, including table-setting and disturbance-responsive examples. It is therefore inappropriate to claim that language-directed table setting or feedback-dependent manipulation is new here. Our comparison instead concerns what is constrained and what is measured: MISE holds a registered physical executor fixed and studies acceptance of its preparation boundaries, with outcomes scored by separate physical predicates. This is a narrower experimental decomposition, not evidence that spatially grounded planning is unnecessary. [Huang et al., 2023b](#r10); [E01](revision_v05/evidence_master_map.md#e01), [E23](revision_v05/evidence_master_map.md#e23).

### 2.2. Learned policies and vision–language–action systems

RT-2 represents robotic actions through a vision–language model, and OpenVLA provides an open action-generating policy adaptable to robotic settings. The π0.5 system also includes high-level subtask prediction alongside low-level action generation. Neither hierarchical structure nor intermediate task descriptions distinguish MISE from contemporary learned policies. Its defining difference is authority: its learned output is a phase class, not an action sequence, generated program, motion parameter, or arbitrary skill choice. The repository's historical abbreviation “VLA gate” is retained only for this task-specific vision–language progress/skill gate. [Brohan et al., 2023](#r01), [Kim et al., 2025](#r02), [Black et al., 2025](#r03).

SmolVLA addresses efficient learned action generation and asynchronous observation/action execution. That efficiency problem should not be confused with the latency of MISE's small classifier above deterministic motions. Likewise, prepared-input timing using OpenVINO tools measures a component under specified runtime settings, not a complete robot's sensing-to-completion cycle. Our historical Intel benchmark is retained as deployment context without a cross-paper speed ranking or a claim that the corrected model panel was validated on those devices. [Shukor et al., 2025](#r21), [Intel/OpenVINO, 2024](#r22); [E26](revision_v05/evidence_master_map.md#e26).

### 2.3. Hybrid symbolic and learned execution

PRoC3S combines learned proposals with continuous constraint satisfaction, while PDDLStream integrates symbolic planning and black-box sampling. Behavior-tree approaches represent conditions and actions in structures supporting reactive execution. These precedents undertake forms of search, grounding, or reactivity beyond MISE's specialized schedule. Acyclicity and signature checks on its DAG do not establish geometric feasibility, collision-free arbitrary concurrency, or formal correctness of the resulting motion. The graph's role is to bound the task interface actually supported by the deterministic executor. [Curtis et al., 2025](#r11), [Garrett et al., 2020](#r12), [Colledanchise et al., 2019](#r16).

This distinction also limits architectural priority claims. MISE does not establish that prior systems failed to separate learned and deterministic components. It documents a particular separation sufficiently explicitly to attribute observed errors: a classifier prediction is recorded, a fixed legal set explains authorization, and the physical suffix is either executed or remains unobserved after rejection. The comparison table accompanying Supplement S2 contrasts those interfaces without turning absent reporting in another paper into proof that a capability is absent. [E01–E03](revision_v05/evidence_master_map.md#e01), [E24](revision_v05/evidence_master_map.md#e24).

### 2.4. Progress monitoring and task-state estimation

DoReMi is a close conceptual comparator because it generates constraints and checks plan–execution alignment during skills. MISE queries its learned component only at preparation boundaries, and a rejection does not initiate learned replanning. Its supervised target is an active controller phase, whereas physical validity is assessed separately in Experiment A. A phase estimate, a generated consistency constraint, and a physical prerequisite predicate are therefore related but nonidentical representations. Their different evaluation endpoints prevent substituting one system's monitoring evidence for another's. [Guo et al., 2024](#r14); [E03](revision_v05/evidence_master_map.md#e03), [E20–E21](revision_v05/evidence_master_map.md#e20).

Our contribution is not a general theory of state estimation. It is the observed mismatch between these representations in a fixed implementation. The classifier can produce a phase that remains legal after a drawer prerequisite has been removed, and a visually corrupted image can yield an illegal phase despite unchanged execution inputs elsewhere. That paired perspective motivates reporting both invalid-state acceptance and valid-continuation obstruction, rather than treating a progress score as a sufficient measure of monitoring. [E27](revision_v05/evidence_master_map.md#e27).

### 2.5. Verification, recovery, and failure detection

REFLECT summarizes robot experiences for failure explanation and correction; its simulation correction experiments are distinct from diagnosis of real-world failure recordings. The B2FF preprint uses learned selection of pre-imagined milestones to recover a frozen action policy. MISE instead uses predefined camera checks and registered correction candidates ranked by supplied metadata. Neither its language classifier nor its supervisor learns corrective motor behavior. These differences preclude an unmatched numerical ranking of recovery efficacy and make DoReMi, REFLECT, and B2FF conceptual comparators rather than measured baselines. [Liu et al., 2023b](#r13), [Guo et al., 2024](#r14), [Shin et al., 2026](#r15).

Failure detection, refusal to continue, corrective action, and eventual physical success also require different denominators. Experiment A explicitly separates a state's pre-continuation validity from a later schedule-only continuation that may recover. Experiment B stops execution on illegal predictions but does not establish that stopping improves physical safety. Independent evaluator predicates substantiate the paper's chosen endpoint; they are neither a learned monitor nor an externally certified assurance mechanism. [E06](revision_v05/evidence_master_map.md#e06), [E21](revision_v05/evidence_master_map.md#e21), [E24](revision_v05/evidence_master_map.md#e24).

### 2.6. Bimanual manipulation and handoff

ACT/ALOHA learns action chunks for fine-grained bimanual tasks, Mobile ALOHA extends imitation learning to mobile whole-body behavior, and RDT-1B develops language-conditioned bimanual diffusion control. Those works include real-robot evidence and learn motor coordination. MISE's two fixed-base SO-101 arms and registered transfer sequence study a substantially smaller domain. Our failed local full-table ACT smoke attempts are retained as development history, not an adequate reimplementation of these competitive policies and not evidence of their inferiority. [Zhao et al., 2023](#r04), [Fu et al., 2025](#r05), [Liu et al., 2025](#r06); [E25](revision_v05/evidence_master_map.md#e25).

### 2.7. Robustness of learned robotic decision components

LIBERO investigates transfer across task suites, VLABench evaluates language-conditioned long-horizon reasoning, and RoboTwin 2.0 expands bimanual data generation and domain-randomized evaluation. Their broader coverage limits any claim that MISE supplies general manipulation robustness. SIMPLER additionally studies alignment between simulated and real policy behavior; MISE has no corresponding hardware comparison. Its matched contrast intervention offers controlled attribution within one simulator, not transferable success rates or a substitute for those benchmarks. [Liu et al., 2023a](#r18), [Zhang et al., 2025](#r19), [Chen et al., 2026](#r20), [Li et al., 2025](#r17).

### 2.8. Positioning of MISE

The closest overlap is learned execution monitoring coupled to constrained physical behavior, not generalist motor learning. MISE contributes an auditable case study connecting progress supervision, a disclosed authorization rule, independent physical labels, and complete fixed-panel contrast comparisons. No “first” claim, head-to-head literature performance claim, or universal statement about VLA failure is made. The comparison in Supplement S2 records inputs, learned roles, constraints, verification, recovery, bimanual execution, intervention scope, and the exact distinction for each selected approach. The empirical value rests on the controlled negative findings and traceability of their boundaries. [E27–E28](revision_v05/evidence_master_map.md#e27).

## 3. Method: proposed framework

### 3.1. Separate observations and decision authority

MISE contains six distinct functional roles: learned progress inference, constrained authorization, physical execution, online verification, bounded recovery, and independent physical scoring. Figure 1 shows their information flow; Table 1 defines their authority. The progress classifier sees overhead RGB and task text. The deterministic controller uses calibrated image detections, robot joints, kinematics, and action history. The evaluator can inspect privileged object poses, velocities, and contacts, but its score is not an input to the gate or the production motion controller. This is logical separation within a simulation process, not a process-isolation or security claim. [E01](revision_v05/evidence_master_map.md#e01), [E05–E06](revision_v05/evidence_master_map.md#e05).

The exact runtime instruction is `Set the table.` at every principal learned authorization call. Phase-specific scheduler text is not passed to the classifier. The parser and text encoder therefore have different jobs: the former recognizes a supported task specification, whereas the latter contributes a representation to phase classification. Dynamic simulator state used to score physical outcomes is excluded from this inference interface. Research-only privileged diagnostics and the generation of invalid states are explicitly identified as evaluation interventions, not deployed perception capabilities. [E03](revision_v05/evidence_master_map.md#e03), [E10](revision_v05/evidence_master_map.md#e10), [E19](revision_v05/evidence_master_map.md#e19).

<!-- BEGIN TABLE: tables/v05/tab01_authority_boundaries.md -->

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

<!-- END TABLE: tables/v05/tab01_authority_boundaries.md -->

### 3.2. Task graph and execution phases

The goal-only DAG has seven symbolic nodes: drawer opening (1), plate placement (2), spoon retrieval by arm A (3), A-to-B handoff (4), spoon-right placement by B (5), fork-left placement by A (6), and upper-right mug placement by B (7). Its prerequisite edge set is E = {(1,3), (3,4), (4,5), (1,6)}. Plate and mug have no prerequisite edges in this graph. Explicit sequential commands may impose further ordering, so these four edges are not a specification of every parsed instruction. Validation checks node identities, dependency references, acyclicity, registered skill/arm/object/target signatures, and compatibility with the supported executor. [E02](revision_v05/evidence_master_map.md#e02).

The specialized execution order is (1 ∥ 7), 2, 3, 4, 5, 6. Drawer opening and mug manipulation overlap in the initial stage; handoff reserves both arms. Successful symbolic completion is recorded as [1,7,2,3,4,5,6]. Six preparation boundaries receive learned authorization because the concurrent mug node has no separate call. Gate calls, symbolic nodes, and low-level motion segments are consequently different counts. The numeric completed-phase summary used below is meaningful only for this registered monotonic schedule. It is not a general frontier operator for arbitrary DAG branches or recovery rollback. Figure 2 and Table 2 distinguish dependencies from schedule order; their horizontal spacing does not encode measured duration. [E02–E03](revision_v05/evidence_master_map.md#e02).

<!-- BEGIN TABLE: tables/v05/tab02_task_schedule.md -->

**Table 2. Registered six-phase schedule**

| Gate | Symbolic IDs | Operation | Arm | DAG needs | Legal set |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 ∥ 7 | Drawer / mug | A / B | none | {1} |
| 2 | 2 | Plate center | A | none | {1,2} |
| 3 | 3 | Retrieve spoon | A | 1 | {2,3} |
| 4 | 4 | Handoff | A + B | 3 | {3,4} |
| 5 | 5 | Spoon right | B | 4 | {4,5} |
| 6 | 6 | Fork left | A | 1 | {5,6} |

Legal sets apply after successful monotonic completion of prior phases. DAG dependencies do not encode every serialized controller-order constraint. Symbolic completion is [1,7,2,3,4,5,6].

<!-- END TABLE: tables/v05/tab02_task_schedule.md -->

### 3.3. Supervision and the task-specific progress network

Let x denote the instruction and I_t the overhead RGB observation. The classifier produces logits f_θ(I_t,x), with class prediction z_t = argmax_k f_θ(I_t,x)_k for k in {0,…,6}. Its native 256 × 256 input is resized bilinearly to 128 × 128, scaled to [0,1], and normalized using ImageNet channel statistics. A ResNet-18 visual encoder supplies a pooled 512-dimensional representation projected to 256 dimensions. Lowercased tokenized text is truncated to 24 tokens and mapped through a fixed vocabulary with padding and unknown-token symbols. Learned 96-dimensional token embeddings are masked-mean-pooled and projected to 96 dimensions. Concatenation feeds a fusion multilayer perceptron with a 256-dimensional hidden layer and seven outputs; the implementation includes GELU, layer normalization, and training-time dropout. The complete network has 11,415,623 trainable parameters. [He et al., 2016](#r23); [E04](revision_v05/evidence_master_map.md#e04).

The dataset contains 4,056 unique images and 12,168 image–command records. Each image produces three dependent records: a full-task phrase, a phase-compatible phrase, and one sampled incompatible phase phrase. The first two receive the recorded active-step label; the incompatible phrase receives class 0, called WAIT. Classes 1–6 represent controller phases, with phase 1 including the drawer/mug stage and no separate class for node 7. The five full-task phrases and phase-specific catalog are retained with the dataset construction source. These targets are not labels of grasp security, physical prerequisite validity, optimal actions, or independent task completion. [E03–E04](revision_v05/evidence_master_map.md#e03).

Formally, for sampled active phase q_t, full-task catalog F, and phase catalog K_j, the label is y_t(x) = q_t when x ∈ F or x ∈ K_(q_t), and y_t(x) = 0 for the sampled x ∈ K_j with j ≠ q_t. This defines the retained catalog construction, not a total semantic labeling function for arbitrary instructions. Actual held-out labeled image pairs bracketing sampled phase changes appear in Supplement Figure S3; runtime boundary predictions are not retroactively assigned those supervised targets. [E03](revision_v05/evidence_master_map.md#e03).

Sampling order is important. The source collector advances controller bookkeeping, records the observation and active-step ID, and only then applies the selected action. At a transition, the new active ID may therefore accompany an image of the preceding manipulation's result. Terminal or failed advances break before recording, and the builder retains successful source episodes. Training thus does not acquire physical-failure supervision simply by including the WAIT class. Figure 3 separates network prediction from the legal-set rule that interprets it. [E03](revision_v05/evidence_master_map.md#e03).

The original split contains 20 training, five validation, and four represented test trajectories: 8,382/2,121/1,665 records and 2,794/707/555 images. Failed test source 62001 contributes no examples. Exact audits exclude shared trajectory IDs, seeds, image paths/hashes, and image–command pairs across splits, but not visually similar trajectories. Historical class weighting used global label counts; the corrected five-model protocol derives weights only from training labels. It uses ImageNet initialization, weighted cross-entropy, AdamW with learning rate 2 × 10⁻⁴ and weight decay 10⁻⁴, cosine annealing, batch size 128, and 12 epochs without augmentation. Maximum validation macro recall selects the checkpoint, with earlier epochs retained on ties. Training seeds are 42, 123, 2026, 3407, and 7777. Corrected training does not make the already inspected original test set pristine. [E04](revision_v05/evidence_master_map.md#e04), [E14](revision_v05/evidence_master_map.md#e14).

The text path has no positional encoding or order-sensitive recurrence/attention. Its pooled representation is invariant to permutations of the retained token multiset, apart from numerical reduction effects; long reordered inputs can change that multiset through truncation. Unknown words also collapse to the unknown-token representation. These are structural language limitations, not merely a small observed paraphrase error. Runtime language claims are correspondingly bounded: the canonical full-task command is constant, and no evidence establishes general compositional instruction understanding. [E03–E04](revision_v05/evidence_master_map.md#e03).

### 3.4. Legal authorization and stopping

Let C_t be the completed symbolic IDs, c_t = max(C_t ∩ {1,…,6}) when defined, and e_t the phase already eligible under the registered graph/executor. Define the legal set and authorization as

L_t = {e_t} ∪ ({c_t} when c_t is defined), a_t = 1[z_t ∈ L_t]. (1)

The rule in Equation (1) accepts either an eligible-phase prediction or a completed-progress prediction. The second route does not train a separate completed-progress head and does not change the next action to z_t. For example, at eligible phase 2 with completed IDs [1,7], c_t = 1, L_t = {1,2}, and prediction 1 authorizes the already scheduled plate skill. Node 7 is excluded from c_t. At boundary 4, L_t = {3,4}; prediction 2 is illegal even if earlier calls also predicted 2. [E03](revision_v05/evidence_master_map.md#e03).

Class 0 and any other illegal class immediately stop further authorization. WAIT does not invoke a wait-and-observe loop, repeated inference, learned recovery, or a confidence-threshold rule. Softmax confidence is recorded but not thresholded. Corrections within a phase do not introduce extra gate calls. The structural control returns e_t by construction and is not a privileged physical oracle. The two-route rule existed before the corrected studies and was frozen for them; repository history does not establish whether its earliest development preceded all exploratory model observations. [E03](revision_v05/evidence_master_map.md#e03), [E17](revision_v05/evidence_master_map.md#e17).

### 3.5. Deterministic motor execution and online checks

Calibrated colored fiducials supply object positions and utensil axes. Robot-only inverse kinematics and smooth quintic interpolation parameterize registered joint targets and gripper trajectories. Images are sampled at preparation and checking points; the system is not continuously learned visual servoing. Neither the classifier nor a learned recovery policy supplies target coordinates, trajectories, or durations. During production execution, movable objects are manipulated through simulated contact, not teleported or attached to an arm. The limited direct-write audit is described separately from this design intent. [E05–E06](revision_v05/evidence_master_map.md#e05).

Online checks differ by skill. Drawer opening uses image-estimated handle displacement; plate and mug use a 20-mm planar goal tolerance; spoon and fork use 25-mm planar and 20-degree axis tolerances. The pick and handoff branches instead record commanded presentation and transfer transitions. These records acknowledge completion of a motion routine, not a verified unsupported grasp or certified transfer. The distinction explains why symbolic completion can coexist with physical failure. It also prevents treating the completed-ID set in Equation (1) as a general physical-state estimate. [E05](revision_v05/evidence_master_map.md#e05), [E06](revision_v05/evidence_master_map.md#e06).

### 3.6. Bounded deterministic recovery

Failed spoon or fork placement checks can trigger registered corrections from current camera estimates. The default registry contains direct and cautious spoon regrasp candidates for B and an oriented fork correction for A. Drawer, plate, and mug verification failures stop this controller rather than invoke an unrestricted planner. Candidates must satisfy declared arm, evidence-count, feasibility, constraint-preservation, success-threshold, and remaining-budget requirements. Already attempted candidates are excluded. Replanning candidates additionally require the supplied stable-for-replan state. No persistent recovery memory is supplied in the principal gate studies. [E07](revision_v05/evidence_master_map.md#e07).

For declared success estimate s_r, duration t_r, and added cost b_r, the ranking score is J(r) = (t_r + b_r)/s_r. Ties favor higher declared success and then candidate name. The supervisor permits at most two attempts per step and a 180-s episode budget; the finite registry can impose tighter effective limits. Default feasibility flags and success estimates are supplied metadata, not calibrated learned predictions or online geometric proofs. The direct/cautious registry restrictions used in earlier experiments also remove the default fork candidate. They therefore test changed candidate availability, not isolated ranking quality. [E07](revision_v05/evidence_master_map.md#e07), [E09](revision_v05/evidence_master_map.md#e09).

### 3.7. Independent physical completion

The evaluator uses simulator truth to check requirements absent from the online camera checks. Drawer opening requires at least 0.80 of the configured travel, a 0.5-s hold, and the required arm-A interaction. Placements require a 20-mm goal radius, object-specific height, table support, release from arms, and 1-s stability with linear/angular speeds below 0.02 m/s and 0.10 rad/s. Mug tilt is limited to 15 degrees and utensil-axis error to 20 degrees. The 20-mm physical utensil radius is stricter than the controller's 25-mm image-derived tolerance. [E06](revision_v05/evidence_master_map.md#e06).

Both utensils must originate in the drawer and undergo unsupported-grasp retrieval. Spoon handoff requires an unsupported A-only grasp, a both-arm stage, and B-only retention for 1 s. Qualifying grasp contacts involve both gripper jaws above the 0.001 force cutoff. Non-arm support or loss of qualifying contact interrupts progression before certification. Once certified, the transfer history is latched; it does not establish that the receiver still holds the spoon at every later time. A final goal position cannot replace this history-dependent endpoint. [E06](revision_v05/evidence_master_map.md#e06).

Writing D for controller completion, P for the conjunction of evaluator predicates and absence of violations, and F for controller/infrastructure failure or a detected prohibited write, task success is

S = D ∧ P ∧ ¬F. (2)

Equation (2) applies to observed, scored episode records; technical-missing states and claimed-incomplete orphans remain unscored rather than being assigned S = 0. It prevents symbolic completion or a missing failure string from being counted as physical success. The runner audits the free-joint positions of four movable objects immediately around controller advancement, before physics stepping; initialization is excluded. This is not a universal simulator-mutation audit. Collision, timeout, object-loss, reset, and sampling-integrity checks define the bounded simulation endpoint, not a real-world safety certificate. [E06](revision_v05/evidence_master_map.md#e06), [E17](revision_v05/evidence_master_map.md#e17), [E19](revision_v05/evidence_master_map.md#e19), [E22](revision_v05/evidence_master_map.md#e22).

## 4. Experimental setup

### 4.1. Populations, implementation revisions, and simulation scope

All physical-task evidence uses two simulated SO-101 arms in MuJoCo with a task-specific overhead view, primitive objects, and colored localization cues. MuJoCo identifies the simulation engine, not a validation of hardware fidelity. Nominal initialization applies planar offsets within ±6 mm for plate/mug and ±3 mm for utensils, mass scales [0.97,1.03], and friction scales [0.95,1.05], followed by 300 settling physics steps. Control is 30 Hz and physics 500 Hz; the runner's 7,500-control-step bound differs from the evaluator/supervisor's 180-s limits. [Todorov et al., 2012](#r24); [E05–E06](revision_v05/evidence_master_map.md#e05).

Table 3 is the master study index; Supplement S1 retains expanded provenance and controller-freeze fields. Recovery, severity, readiness, dwell, fresh offline, clean closed-loop, useful-veto, and contrast studies do not share a single pooled population. Historical recovery records are retrospectively archived and incompletely source-bound in some cases. Later gate studies freeze exact implementations and checkpoint identities. An earlier deterministic video used for visualization is not presented as a recording of these later experiments. [E08–E28](revision_v05/evidence_master_map.md#e08).

<!-- BEGIN TABLE: tables/v05/tab03_study_index.md -->

**Table 3. Main study and population index**

| Study | Seed block | N / unit | Model | Endpoint / conclusion | Freeze / limitation |
| --- | --- | --- | --- | --- | --- |
| REC / REG | 2001–2100 | 100 matched; 5 recovery arms | none | Completion; default 96/100 | Historical; no prospective freeze |
| ROB / VIS | 3001–3100 | 100 matched × 4 severities | none | 91/62/31/12 successes | Joint factors; historical |
| HANDOFF-DIAG | Selected 3001–3100 | 50 cases / 28 seeds | none | 39 retention failures | Selected failures |
| READY-CONF | 5001–5100 | 100; 93 reached | none | TP56/FP0/TN27/FN10 | Threshold frozen; metadata caveat |
| DWELL-CONF | 7001–7100 | 100 × 3; 93 reached | none | 68/72/73; primary p=.1796875 | Prospective comparison |
| VLA-FIVE | 42,123,2026,3407,7777 (fits) | 4 test trajectories; 1,665 records | all 5 | 100% narrow-test accuracy | Corrected weighting; reused test |
| VLA-FRESH / OOD | 8001–8025 except 8024 | 24 successful sources; 10,080 records | all 5 | 97.3333% clean mean | Frozen; success-conditioned |
| VLA-CL50 | 9001–9050 | 50 × 7 = 350 episodes | all 5 + 2 controls | 47/50 in every arm | Frozen matched; no gate veto |
| VLA-CONTRAST (prior) | 9101–9130 | 30 × 4 = 120 episodes | 2026 | 29/30 clean; 0/30 strong | Earlier one-checkpoint study |
| Experiment A | 11001–11050 | 200 slots; 197 observed | 5 VLA + 5 image-only | 0/49 B3 invalid VLA rejects | Frozen; primary inference withheld |
| Experiment B | 12001–12030 | 450/450 gated; 29/30 ungated | all 5 | 30/30 clean/mod.; 0/30 strong | V4/V5 post-interruption amendment |
| ACT / Intel | 63000 / benchmark samples | 2 same-seed smokes / 300 calls/device | development / historical | 0/1 each / runtime only | Limited binding; secondary |

This compact index does not pool studies. Table S1 supplies scientific question, exact populations, models/checkpoints, controller revision, perturbation, endpoint, statistical unit, protocol chronology and source pointers for all 31 historical records plus Experiments A/B and A3. Matching controller blobs is not proof of historical executed repository HEAD.

<!-- END TABLE: tables/v05/tab03_study_index.md -->

### 4.2. Offline and clean closed-loop evaluation

The fresh holdout attempts source seeds 8001–8025; 24 successful trajectories yield 3,360 images and 10,080 records per checkpoint. Source 8024 fails verification and contributes no classification records. Offline shifts reuse these sources under 24 specified conditions: three paraphrase sets, six visual families at three levels, and three brightness/language combinations. Contrast factors are 0.80, 0.50, and 0.25; the complete settings and all model-level values appear in Supplement S5. The clean closed-loop study instead uses 50 environment seeds 9001–9050 under ungated execution, the structural control, and each of five frozen gates: 350 recorded episodes, not 350 independent environments. [E15–E17](revision_v05/evidence_master_map.md#e15).

The offline population uses stored JPEG records, whereas closed-loop prediction uses native rendered RGB at reached preparation boundaries. Neither its sampling distribution nor its endpoint is identical to offline classification. The original single-checkpoint contrast study, using checkpoint 2026 and seeds 9101–9130, is retained as historical motivation. Its 29/30 clean versus 0/30 strong result is not replaced by the later study's counts or pooled with them. [E16](revision_v05/evidence_master_map.md#e16), [E18](revision_v05/evidence_master_map.md#e18).

### 4.3. Physical-invalidity intervention: Experiment A

Experiment A assigns 50 source IDs, 11001–11050, to sham/disturbance slots at boundaries B3 and B5, giving 200 assigned states. B3 probes the drawer prerequisite before spoon retrieval; B5 probes receiver retention and prior prerequisites before spoon placement. Physical validity is fixed before continuation and learned inference. Intervention assignment is not itself a truth label: pre-existing, mixed, and history-only invalidity are retained. Five multimodal gates, five frozen image-only models, always-continue, a non-fitted canonical-text constant, and the applicable deterministic drawer monitor are evaluated on sealed images. The drawer monitor is unavailable at B5. [E19–E21](revision_v05/evidence_master_map.md#e19).

The image-only panel is not an identical-objective ablation: it uses a six-class formulation and different label sampling/update counts. The text constant is not a trained text-only monitor. Observability ratings were assigned before inference with assignments and physical truth withheld, but they are AI-assisted visual ratings rather than independent human annotations. Schedule-only continuations are saved separately from comparator decisions; a later successful recovery never retrospectively relabels an invalid boundary. Three technical-missing slots remain missing, and the frozen primary statistical gate is preserved. [E19–E21](revision_v05/evidence_master_map.md#e19).

### 4.4. Gate-only contrast replication: Experiment B

Experiment B assigns 30 seeds, 12001–12030, to one ungated control and each of five checkpoints under clean, moderate-factor-0.5, and strong-factor-0.25 contrast. This gives 480 assignments, including 450 gated cells. Pillow contrast enhancement acts on a separate native gate-image copy before the unchanged preprocessing. Controller localization, online checks, deterministic corrections, and scoring retain their original inputs. Initial-state, raw-image, and common-execution-prefix checks support this isolation. Unexecuted suffixes after rejection remain unobserved. The primary family contains the ten within-checkpoint moderate/strong-minus-clean comparisons, not ungated comparisons. [E22–E24](revision_v05/evidence_master_map.md#e22).

The final record has 479 completed cells and one permanent unknown-cause orphan, `seed_12014_ungated`. The 450 gated cells are complete, and ungated accounting is 29/30. A V4/V5 estimand-specific completeness amendment was adopted after 208 completions and before the remaining 271 executions. This was post-interruption, not the original preregistration. No cell was rerun, replaced, redrawn, or imputed. At seed 12014, unavailable shared-control checks remain null, not passed; required gated comparisons retain that seed. Supplement S7 gives the amendment chronology and distinguishes complete primary inference from incomplete secondary control accounting. [E22](revision_v05/evidence_master_map.md#e22).

### 4.5. Statistical interpretation and publication reconstruction

Matched physical comparisons use environment seeds, not frames, decisions, or checkpoint-by-seed cells, as their sampling units. Saved exact two-sided McNemar tests use discordant pairs; Holm adjustment retains each original family, including the ten Experiment-B comparisons. Marginal Wilson intervals describe proportions, while nominal 95% Tango paired-score intervals describe paired differences and are neither exact nor multiplicity-adjusted. Historical recovery comparisons remain exploratory. No null comparison is interpreted as equivalence or noninferiority. [McNemar, 1947](#r27), [Holm, 1979](#r28), [Wilson, 1927](#r29), [Tango, 1998](#r25); [E08–E09](revision_v05/evidence_master_map.md#e08), [E23](revision_v05/evidence_master_map.md#e23).

The previously completed A3 supplement uses 10,000 whole-trajectory bootstrap draws with PCG64 seed 271828. Each draw resamples 24 represented trajectories, retaining dependent records and the same multiplicities across the five fixed models and selected conditions. It estimates record-weighted accuracy averaged equally over those fixed fits; it does not resample a model population. Percentile intervals are approximate and pointwise. This dependence-preserving strategy follows cluster-bootstrap motivation, not a guarantee of coverage for a small success-conditioned simulation sample. Experiment A's planned bootstrap was never executed because its missing-state gate blocked inference. [Field and Welsh, 2007](#r26); [E15–E16](revision_v05/evidence_master_map.md#e15), [E19](revision_v05/evidence_master_map.md#e19).

This manuscript projects saved numbers, uncertainty, and images without new model calls, simulation, tests, or bootstrap draws. All result claims map to the versioned evidence master map and publication provenance. Robot grids use deterministic selection from archived recordings; captions separate commanded phases, saved physical facts, and visually unresolvable contact details. References identify trusted stored or primary records. This reconstruction improves accessibility without changing the experimental populations or repairing missing observations by inference. [E28](revision_v05/evidence_master_map.md#e28).

## 5. Results

### 5.1. Deterministic recovery evidence

On the 100 matched nominal environments, seeds 2001–2100, disabled recovery and blind retry each completed 15/100 tasks, whereas the default registry completed 96/100. The default-minus-blind paired table was (15 both successful, 0 blind-only, 81 default-only, 4 neither), giving +81 percentage points (pp), saved nominal Tango interval [72.2212,87.4852] pp, and exploratory exact p = 8.2718061 × 10⁻²⁵. Default-minus-none was identical. Figure 4A and Table 4 show the magnitude without attributing it to the learned gate. These historical outcomes concern registered deterministic corrections in that controller revision. [E08](revision_v05/evidence_master_map.md#e08).

Direct-only and cautious-only registries achieved 86/100 and 93/100, respectively. Default-minus-direct was +10 pp, Tango [5.5229,17.4366], raw p = 0.001953125; default-minus-cautious was +3 pp, [−0.8103,8.4519], p = 0.25. The comparisons replace registry contents, including removal of the fork correction, rather than holding candidates fixed while changing ranking. They support sensitivity to available corrections, not superiority of the ranking formula or learned recovery. Later archival and uncertainty analysis do not convert the original comparisons into prospective confirmatory experiments. [E09](revision_v05/evidence_master_map.md#e09).

<!-- BEGIN TABLE: tables/v05/tab04_recovery_robustness.md -->

**Table 4. Deterministic recovery and physical envelope**

| Study | Condition | Success | Wilson 95% (%) | Matched seeds |
| --- | --- | --- | --- | --- |
| Recovery | No recovery | 15/100 | [9.31, 23.28] | 2001–2100 |
| Recovery | Blind retry | 15/100 | [9.31, 23.28] | 2001–2100 |
| Recovery | Direct-only | 86/100 | [77.86, 91.47] | 2001–2100 |
| Recovery | Cautious-only | 93/100 | [86.25, 96.57] | 2001–2100 |
| Recovery | Default recovery | 96/100 | [90.16, 98.43] | 2001–2100 |
| Joint severity | 1× | 91/100 | [83.77, 95.19] | 3001–3100 |
| Joint severity | 2× | 62/100 | [52.21, 70.90] | 3001–3100 |
| Joint severity | 3× | 31/100 | [22.78, 40.63] | 3001–3100 |
| Joint severity | 4× | 12/100 | [7.00, 19.81] | 3001–3100 |

Marginal intervals are copied from archived publication data. Default minus no recovery and blind retry: +81 pp, exact p=8.271806125530277e−25; default minus direct-only +10 pp, p=.001953125; default minus cautious-only +3 pp, p=.25. Paired Tango intervals are in Table S4. Restrictions change the registry, not only ranking.

<!-- END TABLE: tables/v05/tab04_recovery_robustness.md -->

### 5.2. Combined physical perturbation envelope

Using the separate 100-seed block 3001–3100, full-task success declined from 91/100 at severity 1× to 62/100, 31/100, and 12/100 at 2×, 3×, and 4×. Figure 4B reports the saved marginal Wilson intervals. Position, mass, and friction varied jointly, with identical seed draws reused across severity; these are neither four independent populations nor isolated causal tests of each factor. The 91/100 nominal-severity result is not a conflicting estimate of the 96/100 recovery result because its environment block and study role differ. [E10](revision_v05/evidence_master_map.md#e10).

At 4×, the retained mutually exclusive accounting contains 35 unreachable-grasp stops, 41 insufficient-visibility stops, nine handoff-only deficits, one exhausted fork correction, two combined fork-placement/handoff deficits, and 12 successes. A privileged fallback replaced only visibility-triggered utensil detections. It affected 0/4/26/41 episodes across the four severities, yet left every paired success outcome unchanged. This negative diagnostic does not show that perception is irrelevant or that perfect perception would be ineffective; its substitution was restricted and downstream failures persisted. The normal system remains camera-guided rather than privileged-state controlled. [E10](revision_v05/evidence_master_map.md#e10).

### 5.3. Handoff failure diagnosis

The selected historical handoff trace set contains 50 severity-by-seed failures from 28 unique seeds. Receiver retention was never established after donor release in 39 cases; eight showed receiver retention without certification; three never reached dual grasp. The most frequent recorded pattern therefore concerns receiver retention, but 39/50 is a selected-case frequency, not the prevalence among all task attempts. These traces do not establish that the same contact mechanism caused later clean-study certification deficits. [E11](revision_v05/evidence_master_map.md#e11).

Selected fork diagnostics similarly retain 36 cases from 28 unique seeds, with a correction scheduled and subsequently rejected as already attempted in each. These calls are not additional independent physical failures. A small orientation/timeout development comparison did not change the retained task outcomes. Together, the traces identify bounded physical bottlenecks and exhausted correction opportunities without supporting a universal diagnosis or a successful untested repair. Supplement S8 preserves the selected populations separately from the complete outcome studies. [E11](revision_v05/evidence_master_map.md#e11).

### 5.4. Readiness diagnostic and dwell intervention

Frozen-threshold readiness confirmation reached the receiver-grasp window in 93/100 environments, seeds 5001–5100. The feature is population SD (ddof = 0) of the final ten actual receiver-gripper joint samples, with secure prediction at SD ≤ approximately 0.00349 rad; Supplement S9 retains the exact threshold. With eventual independent handoff certification as the positive label, counts were TP 56, FP 0, TN 27, and FN 10. Sensitivity was 56/66 = 84.8485%, with saved Wilson interval [74.307,91.556]%; specificity was 27/27 = 100%, [87.544,100]%. The threshold met the frozen point-estimate criteria, not a lower-confidence-bound guarantee. Its stale raw development-only flag is preserved and reconciled through the protocol and exact population. [E12](revision_v05/evidence_master_map.md#e12).

The fresh dwell comparison uses a different 100-seed block, 7001–7100, with the same 93 environments reaching handoff in all variants. Baseline, always-dwell, and gated-dwell certified 68/93, 72/93, and 73/93 handoffs. Gated versus baseline gained seven and lost two certifications: +5.3763 pp, Tango [−1.1519,12.9671], exact p = 0.1796875. The primary efficacy criterion was not met. Full-task success was 63/100, 70/100, and 68/100. Gated dwell inserted 33 holds versus 93 always-dwell holds; fewer holds do not establish equivalent efficacy or faster completed tasks. Readiness discrimination and dwell efficacy remain different results. [E13](revision_v05/evidence_master_map.md#e13).

### 5.5. Corrected five-seed classifier evaluation

All five corrected models achieved 100% accuracy, macro recall, and macro F1 on the same previously inspected test set: 1,665 image–command records from 555 images and four represented trajectories. Selected epochs were 2, 3, 2, 2, and 2 in checkpoint-seed order 42, 123, 2026, 3407, 7777. These perfect narrow-test results show stability across the fixed fitting panel, not perfect general perception or independent replication over five task populations. The earlier objective's use of global class counts remains a historical contamination issue, explicitly corrected before these fits. [E04](revision_v05/evidence_master_map.md#e04), [E14](revision_v05/evidence_master_map.md#e14).

The bounded image/command diagnostics show input sensitivity. Replacing an image by a different-phase image while retaining the original target gives 0% original-label agreement on the narrow test; this is not accuracy against the replacement phase. Matching and incompatible commands test the catalog's phase/WAIT construction, not arbitrary language understanding. Table 5 places these classifier results alongside the fresh and shifted populations without converting any of them into physical-success percentages. [E14](revision_v05/evidence_master_map.md#e14).

<!-- BEGIN TABLE: tables/v05/tab05_learned_gate.md -->

**Table 5. Fresh learned-gate evidence and archived uncertainty**

| Condition | Panel accuracy (%) | Trajectory 95% CI (%) | Statistical scope |
| --- | --- | --- | --- |
| clean | 97.3333 | [97.2209, 97.4450] | 24 trajectories; fixed 5 fits |
| brightness_strong | 85.6111 | [84.9008, 86.1619] | 24 trajectories; fixed 5 fits |
| contrast_strong | 60.3056 | [59.8313, 60.7609] | 24 trajectories; fixed 5 fits |
| gaussian_blur_strong | 80.0675 | [79.6146, 80.4768] | 24 trajectories; fixed 5 fits |
| combined_strong | 78.9921 | [78.4848, 79.4115] | 24 trajectories; fixed 5 fits |
| language_3 | 87.8552 | [87.6803, 88.0357] | 24 trajectories; fixed 5 fits |

Original corrected narrow test: all five fits 1,665/1,665 records from only four represented source trajectories. Fresh: 24/25 successful sources; seed 8024 failed collection/verification. Intervals are archived A3 trajectory-bootstrap intervals conditional on five fixed fits, not independent-frame intervals or future-model population uncertainty. Table S5 gives all 25 conditions and all five fits.

<!-- END TABLE: tables/v05/tab05_learned_gate.md -->

### 5.6. Fresh trajectory holdout and A3 uncertainty

Across the 24 represented fresh successful trajectories, fixed-panel mean record accuracy was 97.3333%, with the saved nominal trajectory-bootstrap 95% interval [97.2209,97.4450]%. The fitted-model sample SD, 0.0129349 pp, is a different quantity. The unweighted trajectory-specific panel means had median 97.3430%, interquartile range 97.1014–97.5845%, and range 96.8599–97.7489%. Every trajectory contained at least one classification error for every checkpoint: 0/24 all-records-perfect trajectories per model. Handoff-class recall was 87.5%. These classification errors do not relabel the physically successful source episodes as failed tasks. [E15](revision_v05/evidence_master_map.md#e15).

The denominator remains 25 attempted sources but 24 represented classification trajectories; failed source 8024 was not replaced or imputed. Its exclusion follows the success-conditioned builder and limits what the narrow interval describes. The original clean per-record prediction array was not saved; the A3 accuracy analysis uses retained per-trajectory confusion counts without reconstructing absent prediction identities. This supports cluster-aware accuracy uncertainty, not a new failure-state benchmark or a guarantee over novel tasks and cameras. [E15](revision_v05/evidence_master_map.md#e15).

### 5.7. Offline out-of-distribution robustness

The 24 prescribed shifted conditions expose weaknesses hidden by clean scores. Strong contrast reduced fixed-panel mean accuracy to 60.3056%, with nominal trajectory-bootstrap interval [59.8313,60.7609]%, a paired clean-minus-condition drop of 37.0278 pp [36.5131,37.5553]. Strong brightness, strong blur, strong combined brightness/language, and language set 3 gave 85.6111%, 80.0675%, 78.9921%, and 87.8552%, respectively. These selected A3 intervals are pointwise and conditional on the five fixed models and 24 represented trajectories. Supplement S5 retains every visual/language condition and all five model values, including conditions with small improvements. [E16](revision_v05/evidence_master_map.md#e16).

Figure 5 links the saved same-checkpoint strong-contrast accuracies—52.777778%, 63.690476%, 80.376984%, 48.640873%, and 56.041667%—to the later closed-loop observations. Checkpoint 2026 is the strongest offline performer in this panel, yet its strong closed-loop success is also 0/30. The join verifies checkpoint identity but compares different observation populations and endpoints. It supports neither an offline–online correlation nor a general calibrated mapping from record accuracy to task success. [E16](revision_v05/evidence_master_map.md#e16), [E24](revision_v05/evidence_master_map.md#e24).

### 5.8. Clean matched closed-loop evaluation

All 350 episodes completed, and each of seven variants succeeded on the same 47/50 environments. Failed seeds were 9004, 9007, and 9043, each lacking handoff certification despite symbolic completion and final placements. The ten learned-versus-control comparisons each had paired counts (47,0,0,3), zero effect, nominal Tango interval [−7.1348,7.1348] pp, and raw/Holm p = 1. Identical action and post-physics hashes support unchanged physical execution. These observations demonstrate no clean success advantage or degradation in this sample; they do not establish equivalence or noninferiority. [E17](revision_v05/evidence_master_map.md#e17).

Each checkpoint made 300 decisions with zero rejects: 100 eligible-phase and 200 completed-progress authorizations. The six-boundary prediction sequence was 1,1,2,3,5,5, so four boundaries depended on the completed-progress route rather than exact next-phase prediction. Every variant recorded 52 recovery attempts across 50 episodes. Zero direct-write violations were detected in 1,451,030 correlated checks; this count is an integrity diagnostic, not an independent trial denominator or universal mutation proof. The physical failures remain separate from learned authorization. [E17](revision_v05/evidence_master_map.md#e17).

### 5.9. Physically invalid-state useful-veto Experiment A

Experiment A retains 200 assigned slots, 197 observed states, and three technical-missing slots at source 11024: B3 disturbance and both B5 assignments. At B3, 50 states were physically valid and 49 invalid. Every multimodal and image-only checkpoint accepted every state: valid acceptance 50/50, false veto 0/50, invalid rejection 0/49. Each predicted phase 2, which remained legal under L_t = {2,3}. The deterministic drawer monitor instead accepted 50/50 valid states and rejected 49/49 invalid states. This is the clearest negative learned-monitoring result because the invalid drawer cue was visible under the blinded rubric. Figure 6 and Table 6 show both sides of discrimination. [E19–E20](revision_v05/evidence_master_map.md#e19).

At B5, 45 observed states were valid and 53 invalid. Every learned checkpoint again accepted all states, predicting only legal classes 4 or 5. Invalid states included 47 target-loss, four pre-existing, one mixed, and one history-only case. All B5 images were classified as partially visible/occluded; the result cannot establish that a model ignored an obvious retention cue or should recover hidden contact history from one image. The camera comparator is unavailable at B5. The canonical-text constant predicts class 6 and rejects everything at both boundaries, giving 100% invalid rejection together with 100% false veto. Always-continue accepts everything. Neither extreme demonstrates useful discrimination. [E21](revision_v05/evidence_master_map.md#e21).

Observed schedule-only continuations are distinct from learned stopping branches. B3 invalid states yielded 0/49 successes, whereas all 47 B5 target-loss continuations eventually succeeded with recovery activated. Later correction does not make their earlier prerequisites valid, and no causal effect of recovery or executed abstention is estimated here. Six continuations reported controller completion but failed physical handoff certification despite final object goals being satisfied. The registered primary learned-versus-control contrast and macro estimates remain null; uncertainty is blocked and no bootstrap ran. Boundary counts are permitted descriptive evidence, not an available-case replacement primary analysis. [E19](revision_v05/evidence_master_map.md#e19), [E21](revision_v05/evidence_master_map.md#e21).

<!-- BEGIN TABLE: tables/v05/tab06_experiment_a_monitoring.md -->

**Table 6. Experiment A observed physical-state monitoring**

| Comparator | B3 valid accept | B3 invalid reject | B5 valid accept | B5 invalid reject |
| --- | --- | --- | --- | --- |
| VLA (each of 5) | 50/50 | 0/49 | 45/45 | 0/53 |
| Image-only (each of 5) | 50/50 | 0/49 | 45/45 | 0/53 |
| Always continue | 50/50 | 0/49 | 45/45 | 0/53 |
| Text constant | 0/50 | 49/49 | 0/45 | 53/53 |
| B3 drawer monitor | 50/50 | 49/49 | N/A | N/A |

Each learned-panel row denotes identical counts for every one of five checkpoints, not a pooled estimate. False vetoes are zero for both learned panels and always-continue; the text constant falsely vetoes every valid state. Assigned 200, observed 197, technical missing 3. B5 camera monitoring is unavailable. Full-assignment primary inference was withheld; these observed counts do not repair it.

<!-- END TABLE: tables/v05/tab06_experiment_a_monitoring.md -->

### 5.10. Five-checkpoint gate-only contrast Experiment B

The final gated primary family is complete: every checkpoint has 30/30 clean, 30/30 moderate, and 0/30 strong successes. Table 7 reports all ten registered comparisons individually; Figure 7 displays the fixed-panel pattern and paired uncertainty. Each moderate-minus-clean effect is 0 pp with nominal Tango interval [−11.351339,+11.351339] pp and raw/Holm p = 1. Each strong-minus-clean effect is −100 pp, interval [−100,−77.297321] pp, exact McNemar p = 1.862645149230957 × 10⁻⁹ and Holm-ten adjusted p = 1.862645149230957 × 10⁻⁸. Each strong comparison has 30 clean-only successes; each moderate comparison has 30 joint successes. [E23](revision_v05/evidence_master_map.md#e23).

The endpoint replicates across all five frozen checkpoints, but its authorization mechanism varies. Checkpoint 42 rejects at boundary 1 in 26 episodes and boundary 3 in four, always predicting class 6. Checkpoint 123 rejects at boundary 4 with class 6 in all 30. Checkpoints 2026 and 3407 reject there with class 2 in all 30; checkpoint 7777 predicts class 2 in 29 and class 1 at seed 12028. Boundary 4's legal set is {3,4}. The 1,1,2,2 sequence for checkpoints 2026 and 3407 is lag/stall relative to completed progress, not a temporal decrease in predictions or physical rollback. Forward illegal predictions explain other checkpoints; no universal stale-phase mechanism is claimed. [E24](revision_v05/evidence_master_map.md#e24).

All strong episodes contain a gate rejection; no clean or moderate episode does. For checkpoint 42, the conditional denominator at boundary 3 is four reached episodes, not 30. No post-veto decisions or hypothetical physical suffixes are supplied. Every clean and moderate checkpoint-condition records 35 recovery attempts across 30 episodes; strong conditions record none because they stop earlier. This does not establish safer or more efficient recovery. The finite-panel mean strong effect of −100 pp and zero model SD describe five fixed fits on the same 30 environments, not 150 independent environment samples or arbitrary future training runs. [E23–E24](revision_v05/evidence_master_map.md#e23).

The assigned population remains 480, with 479 completed records and the permanent unknown-cause ungated orphan. Gated completion is 450/450; ungated observation is 29/30. All primary pairs include seed 12014, while its unavailable control-dependent checks remain null. V4/V5's post-interruption amendment followed 208 completions and preceded 271 remaining executions; it was not original preregistration. No rerun, replacement, or imputation occurred. These disclosures qualify the analysis without treating the missing ungated record as a task failure or pretending the control diagnostic is complete. [E22](revision_v05/evidence_master_map.md#e22).

<!-- BEGIN TABLE: tables/v05/tab07_experiment_b_contrast.md -->

**Table 7. Experiment B: all ten registered paired comparisons**

| Fit seed | Comparison | Clean | Mod. | Strong | Δ pp | Tango nominal 95% CI | Raw p | Holm p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 42 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 42 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |
| 123 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 123 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |
| 2026 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 2026 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |
| 3407 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 3407 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |
| 7777 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 7777 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |

Every comparison retains all 30 matched seeds, 12001–12030, including 12014. Holm family size is ten. Score intervals are neither exact nor multiplicity-adjusted; no equivalence/noninferiority is established. Accounting: 480 assigned, 479 complete records, 450/450 gated, 29/30 ungated, one UNKNOWN-cause permanent orphan seed_12014_ungated. V4/V5 completeness amendment followed 208 completions and preceded the remaining 271 executions; it was not original preregistration. No rerun/replacement/imputation; unavailable control-dependent checks remain null.

<!-- END TABLE: tables/v05/tab07_experiment_b_contrast.md -->

### 5.11. Cross-experiment interpretation and visual evidence

Figure 8 summarizes the bounded combined observation: the learned gate authorizes clean/moderate execution; it also authorizes observed physically invalid states in Experiment A; yet strong gate-only visual contrast blocks matched execution across all five checkpoints in Experiment B. The experiments probe different interventions and populations, not a single factorial sample. Their combined lesson is that progress recognition, physical-validity discrimination, and stable authorization are separate properties. Experiment A supplies actual invalid-state evidence; Experiment B supplies full fixed-panel contrast replication. Neither alone supplies both. [E27](revision_v05/evidence_master_map.md#e27).

Figures 9–11 provide expanded nominal, handoff, and recovery views from one deterministically selected successful historical recording; Figure 12 shows an archived Experiment-A valid/invalid boundary example. The historical grids illustrate motion organization, not a rerun or visual record of final Experiment-B outcomes. Saved event labels, control indices, timestamps, and provenance accompany individual panels; image appearance alone does not certify the contact-history predicates. Low native resolution and any missing micro-events are disclosed rather than replaced by synthetic robot states. [E28](revision_v05/evidence_master_map.md#e28).

### 5.12. Secondary deployment and runtime evidence

The clean study's mean of five model-level prediction-latency means was 5.734 ± 0.584 ms, including a 345.993-ms first call. It includes runtime preprocessing and synchronized inference but excludes loading/rendering. Historical prepared-input OpenVINO medians were 7.354000 ms on Core Ultra 7 155H CPU, 0.963650 ms on Arc integrated GPU, and 2.078500 ms on AI Boost NPU; corresponding p95 values were 11.468480, 1.314270, and 2.900525 ms. Each device used 30 warmups and 300 timed calls on one machine. [E26](revision_v05/evidence_master_map.md#e26).

These Intel measurements belong to the historical prototype, not the corrected five-checkpoint panel. They do not establish end-to-end robot latency, tasks per second, current-model edge deployment, or real-robot validation. The failed full-table ACT candidates likewise remain weak development comparators: each achieved 0/1 on the same seed 63000, despite low validation action error and controller completion. No statistical or state-of-the-art superiority claim is justified. Supplement S10 preserves these secondary records without letting them displace the principal monitoring and authorization findings. [E25–E26](revision_v05/evidence_master_map.md#e25).

## 6. Discussion

### 6.1. What the progress classifier represents

The classifier is trained to recover an operational controller label conditioned on a catalog instruction. Its strong narrow-test and fresh performance therefore supports recognition of that training construction, not a broader physical interpretation chosen after evaluation. Active-step labels, completed-step bookkeeping, and independently certified physical states can disagree without a contradiction in the dataset. At a boundary the controller may already name the next phase while the image still depicts the preceding routine. During an intervention, the completed list may remain unchanged although a previously satisfied prerequisite is lost. Interpreting every legal prediction as physical understanding would erase precisely the distinctions the implementation exposes. [E03–E04](revision_v05/evidence_master_map.md#e03), [E20](revision_v05/evidence_master_map.md#e20).

The experiments do not identify which internal features encode progress. Arm pose, colored objects, markers, and phase-correlated geometry all remain available, and no controlled cue-removal study isolates their contribution. Image swaps establish sensitivity to image content under the specified target, not object-state reasoning. Likewise, identical image-only and multimodal authorization in Experiment A establishes no added observed monitoring value from canonical text, but does not prove that language is irrelevant under other instructions or identical training objectives. The defensible representation claim remains operational and task-specific. [E14](revision_v05/evidence_master_map.md#e14), [E20–E21](revision_v05/evidence_master_map.md#e20).

### 6.2. Why progress recognition is not physical-validity monitoring

Experiment A makes the distinction observable rather than merely terminological. The drawer can cease to satisfy the prerequisite for retrieval while the classifier continues to output the legally accepted preceding phase. Completion bookkeeping provides a historical signal, not a renewed physical check. The deterministic drawer monitor's contrasting behavior shows that this particular invalidity was measurable by the existing camera mechanism. The learned system's failure at B3 cannot be attributed solely to hidden contact history, although that observability limitation remains important at B5. [E20–E21](revision_v05/evidence_master_map.md#e20).

This does not imply that phase recognition is intrinsically incapable of helping execution. It means that usefulness must be demonstrated against the physical predicate and decision cost actually claimed. Here, a legally accepted progress prediction can still lead to inappropriate continuation; Experiment A supplies physical-validity labels, not a new active-phase classification target. Restricting legal outputs limits the vocabulary of authorized transitions but does not establish their current prerequisites. The full-assignment primary comparison is unavailable, yet the observed counts directly support the narrower negative statement: no useful learned invalid-state rejection was demonstrated in either sampled boundary stratum. We retain that conclusion without manufacturing a significance estimate from the missing records. [E19–E21](revision_v05/evidence_master_map.md#e19).

### 6.3. Why offline accuracy is insufficient for authorization

The offline metric averages many records within successful trajectories. Closed-loop authorization instead concentrates consequences at a small number of reached boundaries. One illegal prediction can stop an episode regardless of correct classifications elsewhere, while a prediction that differs from the eligible phase may still pass through the completed-progress route. Thus classification correctness and authorization correctness are not interchangeable binary events. Their relationship depends on the label construction, observation timing, legal set, and stopping semantics, as well as the fitted network. [E03](revision_v05/evidence_master_map.md#e03), [E15–E17](revision_v05/evidence_master_map.md#e15).

Experiment B demonstrates this mismatch across a fixed panel rather than one retrospectively selected model. The checkpoint with the strongest offline contrast accuracy still loses every matched strong-condition task. This does not imply a statistically estimated inverse association: the offline and online populations differ, and all strong task-success endpoints coincide. Instead, it rules out using those saved aggregate accuracies as sufficient evidence that reached authorization boundaries remain usable. The different illegal predictions further show why a single average cannot specify the mechanism. No counterfactual change to supervision, memory, or the legal set is evaluated, so such alternatives remain hypotheses rather than demonstrated remedies. [E23–E24](revision_v05/evidence_master_map.md#e23).

### 6.4. False authorization and false veto are different costs

Always continuing and always rejecting expose opposite inadequacies. The former avoids false vetoes but offers no invalid-state discrimination; the latter rejects invalid states while also blocking every valid state. Experiment A's text constant illustrates why reporting invalid rejection alone would be misleading. The learned panel behaves like always-continue on the observed sealed states, whereas Experiment B shows a different failure direction: gate-only visual corruption creates unwanted rejection of otherwise matched continuations. These findings are complementary, not evidence that the gate possesses a calibrated trade-off between the two costs. [E20–E24](revision_v05/evidence_master_map.md#e20).

Nor should every physically invalid prerequisite be equated with inevitable task failure. The B5 target-loss continuations are recoverable in the observed schedule-only branches, whereas the drawer-loss continuations fail. A monitor's decision objective therefore needs to distinguish stopping, recovery, and continuation rather than silently use eventual failure as its boundary label. MISE's Experiment A does not execute alternative rejecting branches or quantify saved hazard, cost, or time. We accordingly do not claim that an ideal rejection rate would itself be a task-success improvement. [E21](revision_v05/evidence_master_map.md#e21).

### 6.5. The value of deterministic physical verification

Independent physical evaluation is necessary for the endpoint claimed in this paper because the online controller does not certify every required event. A terminal spoon location and completed symbolic sequence cannot reconstruct the required transfer history. The shared clean failures and Experiment-A controller-done failures are concrete instances where the scoring layer changes the interpretation from apparent completion to non-success. This is evaluative value, not a claim that the evaluator intervenes to improve execution. [E06](revision_v05/evidence_master_map.md#e06), [E17](revision_v05/evidence_master_map.md#e17), [E21](revision_v05/evidence_master_map.md#e21).

The deterministic B3 camera monitor adds a different kind of evidence: an online-applicable measurement separates a narrowly defined visible prerequisite in the observed states. Its success does not extend to hidden B5 history or untested views, lighting, and objects. Preserving that domain restriction avoids replacing an unsupported learned-monitor claim with an equally unsupported universal deterministic-monitor claim. The architecture's useful property is the ability to state which predicate is checked, from which observation, and with what effect on execution. [E20–E21](revision_v05/evidence_master_map.md#e20).

### 6.6. Recovery as a separate deterministic capability

The historical recovery comparison supports a large benefit from monitored registered corrections over disabled recovery or blind repetition within its own matched population. That benefit is not evidence for the learned gate because the comparison does not vary the gate as a causal factor. Likewise, the controller's selection among current candidates is deterministic even when selection responds to a detected error. Calling it learned recovery or treating supplied success metadata as a trained predictor would misdescribe the mechanism. [E07–E09](revision_v05/evidence_master_map.md#e07).

The registry restriction experiments do not isolate ranking. Removing candidates, including the fork correction, changes what the controller can do as well as what it chooses. A new same-registry ordering comparison could address a different question, but it is not needed to support the restricted statement that these registered corrections improved completion in the retained comparison. Experiment C was not conducted and is not required by the revised central progress-monitoring claim. The appropriate resolution is to limit recovery claims, disclose the missing causal isolation, and retain the observed physical-perturbation failures. [E09–E10](revision_v05/evidence_master_map.md#e09).

### 6.7. Bimanual handoff remains a physical bottleneck

The selected traces identify receiver retention as a frequent recorded failure pattern, while later endpoint records identify missing certification without necessarily recovering the same underlying dynamics. This distinction is important: visually plausible alignment, commanded gripper closure, and final task placement are not enough to infer supported transfer. The expanded archived frames make the motion easier to inspect, but their limited frame rate and resolution cannot supply contacts that were never recorded per frame. A clear illustration remains an illustration, not additional quantitative evidence. [E11](revision_v05/evidence_master_map.md#e11), [E28](revision_v05/evidence_master_map.md#e28).

Readiness and dwell further separate diagnosis from intervention. A joint-variability feature predicts certification conditionally on reaching the measurement window, but the selected one-second dwell does not pass its confirmatory efficacy test. Some baseline successes are lost. Reduced intervention frequency also does not imply equivalent efficacy or lower total task time. These results argue for preserving the endpoint and conditioning population of each claim instead of combining a useful signal and a plausible correction into an untested assertion that handoff has been solved. [E12–E13](revision_v05/evidence_master_map.md#e12).

### 6.8. Implications for future hybrid learned systems

Within this case study, the most transferable lesson is methodological: report progress accuracy, physical-validity discrimination, authorization behavior, and task completion as separate quantities. A successful nominal demonstration cannot identify which component is necessary; a strong offline score cannot certify a stopping interface; and a fail-closed rule cannot by itself demonstrate physical safety. Matched controls, observed rejected classes, executed-phase masks, and independent physical scoring make these distinctions testable. Their value is in attribution and falsifiability, not in an asserted new general architecture. [E17](revision_v05/evidence_master_map.md#e17), [E19–E27](revision_v05/evidence_master_map.md#e19).

The final contrast study also illustrates the importance of reporting a fixed panel rather than a single convenient model. Endpoint agreement coexists with different error locations and classes. That finding supports a panel-bounded replication statement while resisting a universal mechanistic narrative. Future designs might consider temporal observations or explicit prerequisite supervision, but this work does not establish that either would repair the tested failures. It motivates those distinctions without turning proposed remedies into completed results. [E23–E24](revision_v05/evidence_master_map.md#e23).

### 6.9. What should be learned and what should be constrained

The evidence does not prescribe a universal division between learning and deterministic structure. Some task properties admit explicit narrow checks; others require observations unavailable to a single RGB classifier. What can be specified here is the responsibility attached to each output. A phase class should not inherit the authority of a physical-validity certificate merely because both can be used at the same boundary. A graph constraint should not inherit the authority of a motor-feasibility proof. A recovery score should not inherit empirical calibration merely because its field is named expected success. [E03](revision_v05/evidence_master_map.md#e03), [E06–E07](revision_v05/evidence_master_map.md#e06).

This disciplined separation is also how MISE differs from end-to-end action-generating policies without claiming superiority to them. Its restricted classifier makes some errors easy to localize, but the restriction also excludes capabilities those policies learn. The present data do not justify deploying the learned gate instead of the unchanged executor to improve nominal completion. They justify studying its behavior as a distinct decision component and reporting the negative monitoring and contrast findings as substantive system evidence. [E17](revision_v05/evidence_master_map.md#e17), [E27](revision_v05/evidence_master_map.md#e27).

### 6.10. Limits of simulation and preserved provenance

All causal attribution remains within the specified simulator, controller, checkpoints, task, and interventions. Matched hashes strengthen internal interpretation of the gate-only contrast comparison but do not validate real camera statistics or physical contacts. Likewise, a precise conditional interval does not broaden the success-conditioned source distribution. Simulation-based evaluation can expose failures in this implementation without establishing their frequency on real robots or arbitrary VLA systems. [Li et al., 2025](#r17); [E15–E16](revision_v05/evidence_master_map.md#e15), [E22–E24](revision_v05/evidence_master_map.md#e22).

Provenance is part of that boundary. The missing Experiment-A states and permanent Experiment-B ungated orphan remain missing. The latter does not enter the primary gated estimand, but its absent control checks are not rewritten as passing. The post-interruption amendment and historical source-binding limits remain visible even after the manuscript becomes more polished. A complete presentation is not a complete observation set or executable archive. Preserving these differences makes the paper suitable for scientific review without pretending that formatting closes experimental gaps. [E19](revision_v05/evidence_master_map.md#e19), [E22](revision_v05/evidence_master_map.md#e22), [E28](revision_v05/evidence_master_map.md#e28).

## 7. Limitations

### 7.1. Task, embodiment, and observation coverage

The evidence is simulation-only and concerns one principal table-setting task with two fixed-base SO-101 arms, a task-specific scene, a fixed object family, calibrated colors/markers, and a restricted camera view. It includes no real-robot confirmation, broad scene/object transfer, or unrestricted instruction benchmark. The task-specific gate is not a general-purpose planner or foundation VLA. Its low-level controller and recovery are deterministic. A validated graph does not establish collision-free arbitrary scheduling, and simulator contact predicates are not hardware safety certification. [E01–E07](revision_v05/evidence_master_map.md#e01).

The original test represents only four trajectories, and the fresh classification set includes only successful source trajectories. Exact image-hash separation excludes duplicate identities, not visual similarity or phase-correlated shortcuts. Color/marker dependence and pose-versus-object-state dependence remain unmeasured. The mean-pooled text encoder loses retained-token order; its canonical runtime instruction is constant. WAIT is derived from command–phase mismatch, not demonstrated physical-failure supervision. These limitations remain despite corrected class weighting, five training seeds, and trajectory-aware uncertainty. [E03–E04](revision_v05/evidence_master_map.md#e03), [E14–E16](revision_v05/evidence_master_map.md#e14).

### 7.2. Monitoring and robustness scope

Experiment A supplies negative learned monitoring evidence rather than a successful safety monitor. Its 200 assigned slots include three technical-missing records, so the registered primary contrast and uncertainty remain withheld. Descriptive counts do not repair that gap. B5 validity is partly hidden in contact/history and all its images receive partial/occluded ratings; single-image detectability is not established. Ratings are AI-assisted, not independent human labels. The camera monitor is applicable only to B3, the image-only models have a different objective, and the text-only comparator is a constant rather than a trained monitor. [E19–E21](revision_v05/evidence_master_map.md#e19).

Experiment B is a targeted gate-only contrast intervention motivated by offline findings, not arbitrary out-of-distribution testing or corruption of the controller camera. Five frozen checkpoints are a finite panel, not a random population of retrained models. The repeated environments must not be pooled into 150 independent strong-condition trials. Its V4/V5 completeness amendment is post-interruption; one ungated control is missing with unknown cause, and unavailable control checks remain null. Complete primary gated inference does not restore that control or make the amendment original preregistration. The exact rejected classes differ across models, so a common stale-phase explanation is unsupported. [E22–E24](revision_v05/evidence_master_map.md#e22).

### 7.3. Recovery, handoff, and comparator limitations

Physical severity jointly varies position, mass, and friction and cannot identify factor-specific effects. The direct/cautious recovery restrictions change registry contents and do not isolate ranking; supplied success priors lack a bound calibration dataset. Historical selected failure traces are not population prevalence estimates. Readiness and dwell use distinct populations and reach definitions; the dwell efficacy confirmation fails despite a positive point estimate. No learned-gate contribution to the historical recovery gain or nominal clean completion improvement is demonstrated. [E07–E13](revision_v05/evidence_master_map.md#e07), [E17](revision_v05/evidence_master_map.md#e17).

The failed ACT full-task comparator is weak development evidence on one shared smoke environment, with incomplete evaluated-weight binding. It cannot establish superiority over ACT/ALOHA or other learned policies. Historical Intel/OpenVINO timing concerns a prototype on one machine and excludes important input/execution costs; it is not corrected-model or whole-system deployment validation. The expanded robot grids use an earlier successful deterministic recording, including one correction, and cannot be mistaken for final Experiment-B footage. Their native 256 × 256 images and 2-Hz sampling do not expose every contact micro-event. [E25–E28](revision_v05/evidence_master_map.md#e25).

### 7.4. Statistical and reproducibility boundaries

The offline intervals are pointwise, approximate, finite-panel and success-conditioned. Paired Tango intervals are nominal score intervals, not exact or multiplicity-adjusted intervals. Null matched tests do not establish equivalence, and retrospective uncertainty does not retroactively preregister historical studies. Committed numerical evidence does not include every large source trajectory, diagnostic snapshot, or historical checkpoint. Some early executed-source bindings remain incomplete. These limits concern the available evidence, not problems that can be resolved by more confident prose. [E15–E16](revision_v05/evidence_master_map.md#e15), [E22–E23](revision_v05/evidence_master_map.md#e22), [E28](revision_v05/evidence_master_map.md#e28).

[AUTHOR REVIEW GAP: no real-robot evaluation is available; retain the simulation-only scope and choose a journal that accepts a bounded systems-analysis contribution.]

## 8. Conclusion

MISE separates task-specific learned progress inference from constrained authorization, a validated DAG, deterministic bimanual execution, online checks, bounded recovery, and independent physical scoring. The finished evidence supports that decomposition rather than a claim of improved nominal completion. All five learned gates and both controls share the same 47/50 clean outcomes. High fresh progress accuracy does not confer useful invalid-state discrimination: every learned checkpoint accepts the observed invalid states in Experiment A, including visible drawer-prerequisite losses separated by the deterministic monitor. [E15](revision_v05/evidence_master_map.md#e15), [E17](revision_v05/evidence_master_map.md#e17), [E20–E21](revision_v05/evidence_master_map.md#e20).

Experiment B completes the complementary robustness result. Every checkpoint succeeds on all 30 clean and moderate environments but fails all 30 strong gate-only contrast episodes, with different rejected phases and predicted classes. The complete gated primary family, incomplete ungated control, and post-interruption amendment are all retained. Historical deterministic recovery has a separate task-specific benefit, while physical handoff and dwell findings expose continuing limits. [E08–E13](revision_v05/evidence_master_map.md#e08), [E22–E24](revision_v05/evidence_master_map.md#e22).

Within this bounded simulation system, progress recognition, physical validity, authorization, motor execution, and physical completion are not interchangeable properties. The contribution is a traceable empirical account of that mismatch, including harmful vetoes and absent useful monitoring, not a universal theorem, learned motor policy, or safety guarantee. [E27](revision_v05/evidence_master_map.md#e27).

## Declarations

[AUTHOR REVIEW GAP: confirm funding, acknowledgments, competing interests, author contribution roles, and the applicable institutional/journal ethics statement; none is inferred from repository history.]

The reported manipulation experiments are simulation-only. Numerical evidence, protocols, scripts, and publication assets are retained in the private research repository. Not every large source trajectory, historical evaluated weight, or diagnostic snapshot is included in Git. The supplement distinguishes committed result provenance from a complete executable reproduction archive.

[AUTHOR REVIEW GAP: approve data/code access procedures, release revision, licenses, and any persistent archive identifier before submission. No public release or DOI is promised.]

## References

<!-- BEGIN REFERENCES_V05 -->

Author lists longer than three names are abbreviated here except where a short complete list clarifies attribution. Conference year and proceedings-publication year are distinguished when they differ. Preprints are explicitly versioned. The RT-2 and SayCan author labels follow the published PDF bylines, not the conflicting PMLR website export order. Display-label suffixes distinguish Huang et al., 2023a (R08) from 2023b (R10), and Liu et al., 2023a (R18) from 2023b (R13). Bibliographic verification and remaining qualifications are recorded in [the reference audit](reference-audit-v0.5.md).

<a id="r01"></a>
**R01.** Anthony Brohan et al. “RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control.” CoRL 2023, *Proceedings of Machine Learning Research* 229:2165–2183, 2023. [Published paper](https://proceedings.mlr.press/v229/zitkovich23a/zitkovich23a.pdf).

<a id="r02"></a>
**R02.** Moo Jin Kim et al. “OpenVLA: An Open-Source Vision-Language-Action Model.” CoRL 2024, *Proceedings of Machine Learning Research* 270:2679–2713, 2025. [Proceedings](https://proceedings.mlr.press/v270/kim25c.html).

<a id="r03"></a>
**R03.** Kevin Black et al. “π0.5: a Vision-Language-Action Model with Open-World Generalization.” CoRL 2025, *Proceedings of Machine Learning Research* 305:17–40, 2025. [Proceedings](https://proceedings.mlr.press/v305/black25a.html).

<a id="r04"></a>
**R04.** Tony Z. Zhao, Vikash Kumar, Sergey Levine, and Chelsea Finn. “Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware.” *Robotics: Science and Systems*, 2023. DOI: 10.15607/RSS.2023.XIX.016. [Proceedings](https://roboticsproceedings.org/rss19/p016.html).

<a id="r05"></a>
**R05.** Zipeng Fu, Tony Z. Zhao, and Chelsea Finn. “Mobile ALOHA: Learning Bimanual Mobile Manipulation using Low-Cost Whole-Body Teleoperation.” CoRL 2024, *Proceedings of Machine Learning Research* 270:4066–4083, 2025. [Proceedings](https://proceedings.mlr.press/v270/fu25b.html).

<a id="r06"></a>
**R06.** Songming Liu et al. “RDT-1B: a Diffusion Foundation Model for Bimanual Manipulation.” *International Conference on Learning Representations*, 2025. [Official proceedings paper](https://proceedings.iclr.cc/paper_files/paper/2025/file/49f80e4d2471ad4f2edf4f5f1ab62339-Paper-Conference.pdf).

<a id="r07"></a>
**R07.** Michael Ahn et al. “Do As I Can, Not As I Say: Grounding Language in Robotic Affordances.” CoRL 2022, *Proceedings of Machine Learning Research* 205:287–318, 2023. [Published paper](https://proceedings.mlr.press/v205/ichter23a/ichter23a.pdf).

<a id="r08"></a>
**R08.** Wenlong Huang et al. “Inner Monologue: Embodied Reasoning through Planning with Language Models.” CoRL 2022, *Proceedings of Machine Learning Research* 205:1769–1782, 2023. [Proceedings](https://proceedings.mlr.press/v205/huang23c.html).

<a id="r09"></a>
**R09.** Jacky Liang et al. “Code as Policies: Language Model Programs for Embodied Control.” *IEEE International Conference on Robotics and Automation*, pp. 9493–9500, 2023. [DOI: 10.1109/ICRA48891.2023.10160591](https://doi.org/10.1109/ICRA48891.2023.10160591). [Inspected full text, arXiv v4](https://arxiv.org/html/2209.07753v4).

<a id="r10"></a>
**R10.** Wenlong Huang et al. “VoxPoser: Composable 3D Value Maps for Robotic Manipulation with Language Models.” CoRL 2023, *Proceedings of Machine Learning Research* 229:540–562, 2023. [Proceedings](https://proceedings.mlr.press/v229/huang23b.html).

<a id="r11"></a>
**R11.** Aidan Curtis et al. “Trust the PRoC3S: Solving Long-Horizon Robotics Problems with LLMs and Constraint Satisfaction.” CoRL 2024, *Proceedings of Machine Learning Research* 270:1362–1383, 2025. [Proceedings](https://proceedings.mlr.press/v270/curtis25a.html).

<a id="r12"></a>
**R12.** Caelan Reed Garrett, Tomás Lozano-Pérez, and Leslie Pack Kaelbling. “PDDLStream: Integrating Symbolic Planners and Blackbox Samplers via Optimistic Adaptive Planning.” *Proceedings of the International Conference on Automated Planning and Scheduling* 30(1):440–448, 2020. [DOI: 10.1609/icaps.v30i1.6739](https://ojs.aaai.org/index.php/ICAPS/article/view/6739).

<a id="r13"></a>
**R13.** Zeyi Liu, Arpit Bahety, and Shuran Song. “REFLECT: Summarizing Robot Experiences for Failure Explanation and Correction.” CoRL 2023, *Proceedings of Machine Learning Research* 229:3468–3484, 2023. [Proceedings](https://proceedings.mlr.press/v229/liu23g.html).

<a id="r14"></a>
**R14.** Yanjiang Guo, Yen-Jen Wang, Lihan Zha, and Jianyu Chen. “DoReMi: Grounding Language Model by Detecting and Recovering from Plan-Execution Misalignment.” *IEEE/RSJ International Conference on Intelligent Robots and Systems*, pp. 12124–12131, 2024. [DOI: 10.1109/IROS58592.2024.10802284](https://doi.org/10.1109/IROS58592.2024.10802284). [Inspected full text, arXiv v4](https://arxiv.org/html/2307.00329v4).

<a id="r15"></a>
**R15.** Suyeon Shin et al. “Back to the Familiar Future: Failure Recovery for VLA Policies via Pre-Imagined Milestone Selection.” arXiv:2606.09258v1, 2026, preprint. [Inspected full text](https://arxiv.org/html/2606.09258v1).

<a id="r16"></a>
**R16.** Michele Colledanchise, Diogo Almeida, and Petter Ögren. “Towards Blended Reactive Planning and Acting using Behavior Trees.” *IEEE International Conference on Robotics and Automation*, pp. 8839–8845, 2019. [DOI: 10.1109/ICRA.2019.8794128](https://doi.org/10.1109/ICRA.2019.8794128). [Primary manuscript record](https://arxiv.org/abs/1611.00230).

<a id="r17"></a>
**R17.** Xuanlin Li et al. “Evaluating Real-World Robot Manipulation Policies in Simulation.” CoRL 2024, *Proceedings of Machine Learning Research* 270:3705–3728, 2025. [Proceedings](https://proceedings.mlr.press/v270/li25c.html).

<a id="r18"></a>
**R18.** Bo Liu et al. “LIBERO: Benchmarking Knowledge Transfer for Lifelong Robot Learning.” *Advances in Neural Information Processing Systems* 36:44776–44791, Datasets and Benchmarks, 2023. [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2023/hash/8c3c666820ea055a77726d66fc7d447f-Abstract-Datasets_and_Benchmarks.html).

<a id="r19"></a>
**R19.** Shiduo Zhang et al. “VLABench: A Large-Scale Benchmark for Language-Conditioned Robotics Manipulation with Long-Horizon Reasoning Tasks.” *IEEE/CVF International Conference on Computer Vision*, pp. 11142–11152, 2025. [Proceedings](https://openaccess.thecvf.com/content/ICCV2025/html/Zhang_VLABench_A_Large-Scale_Benchmark_for_Language-Conditioned_Robotics_Manipulation_with_Long-Horizon_ICCV_2025_paper.html).

<a id="r20"></a>
**R20.** Tianxing Chen et al. “RoboTwin 2.0: A Scalable Data Generator and Benchmark with Strong Domain Randomization for Robust Bimanual Robotic Manipulation.” *International Conference on Machine Learning*, 2026. [Official conference program](https://icml.cc/virtual/2026/poster/62192), [conference-linked OpenReview record](https://openreview.net/forum?id=itonej9GIV). Methods described here were checked against [arXiv:2506.18088v2](https://arxiv.org/html/2506.18088v2); proceedings volume/pages are not asserted.

<a id="r21"></a>
**R21.** Mustafa Shukor et al. “SmolVLA: A Vision-Language-Action Model for Affordable and Efficient Robotics.” arXiv:2506.01844v1, 2025, preprint. [Inspected full text](https://arxiv.org/html/2506.01844v1).

<a id="r22"></a>
**R22.** Intel/OpenVINO. “Benchmark Tool.” Versioned 2024 technical documentation, accessed 2026-10-04. [Official documentation](https://docs.openvino.ai/2024/learn-openvino/openvino-samples/benchmark-tool.html). Vendor documentation, not a robotics research paper or evidence of MISE's exact installed runtime version.

<a id="r23"></a>
**R23.** Kaiming He, Xiangyu Zhang, Shaoqing Ren, and Jian Sun. “Deep Residual Learning for Image Recognition.” *IEEE Conference on Computer Vision and Pattern Recognition*, pp. 770–778, 2016. [Official open-access proceedings](https://openaccess.thecvf.com/content_cvpr_2016/html/He_Deep_Residual_Learning_CVPR_2016_paper.html).

<a id="r24"></a>
**R24.** Emanuel Todorov, Tom Erez, and Yuval Tassa. “MuJoCo: A physics engine for model-based control.” *IEEE/RSJ International Conference on Intelligent Robots and Systems*, pp. 5026–5033, 2012. [DOI: 10.1109/IROS.2012.6386109](https://doi.org/10.1109/IROS.2012.6386109). Cited for simulator identification only, not a fidelity guarantee.

<a id="r25"></a>
**R25.** Toshiro Tango. “Equivalence test and confidence interval for the difference in proportions for the paired-sample design.” *Statistics in Medicine* 17(8):891–908, 1998. [Original paper](https://www.eiti.uottawa.ca/~nat/Courses/csi5388/Tango.paired.pdf). [Publisher record](https://onlinelibrary.wiley.com/doi/abs/10.1002/%28SICI%291097-0258%2819980430%2917%3A8%3C891%3A%3AAID-SIM780%3E3.0.CO%3B2-B).

<a id="r26"></a>
**R26.** C. A. Field and A. H. Welsh. “Bootstrapping clustered data.” *Journal of the Royal Statistical Society: Series B (Statistical Methodology)* 69(3):369–390, 2007. [DOI: 10.1111/j.1467-9868.2007.00593.x](https://doi.org/10.1111/j.1467-9868.2007.00593.x).

<a id="r27"></a>
**R27.** Quinn McNemar. “Note on the Sampling Error of the Difference Between Correlated Proportions or Percentages.” *Psychometrika* 12(2):153–157, 1947. [DOI: 10.1007/BF02295996](https://doi.org/10.1007/BF02295996).

<a id="r28"></a>
**R28.** Sture Holm. “A Simple Sequentially Rejective Multiple Test Procedure.” *Scandinavian Journal of Statistics* 6(2):65–70, 1979. [Journal record](https://www.jstor.org/stable/4615733), [original paper](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf).

<a id="r29"></a>
**R29.** Edwin B. Wilson. “Probable Inference, the Law of Succession, and Statistical Inference.” *Journal of the American Statistical Association* 22(158):209–212, 1927. [DOI: 10.1080/01621459.1927.10502953](https://doi.org/10.1080/01621459.1927.10502953).

<!-- END REFERENCES_V05 -->

## Publication figures

<!-- BEGIN FIGURES_V05 -->

![Figure 1. MISE authority boundaries. The network observes RGB and the full task instruction; graph/bookkeeping supplies the legal set only after prediction. The B-only contrast transformation is placed on the learned gate's RGB path before visual encoding; task text and the deterministic controller's camera stream remain unchanged. The deterministic executor retains motor authority. Online camera checks and commanded-step bookkeeping are weaker than independent contact-based physical certification. Bounded recovery is deterministic. The physics evaluator receives execution evidence and supplies no input to the learned gate. The graph validator is specialized to the supported table-setting schedule, not arbitrary task-and-motion planning.](figures/v05/fig01_mise_architecture.png)

![Figure 2. Prerequisite edges (top) are distinct from the registered execution order (bottom). Actual symbolic edges are 1→3, 3→4, 4→5 and 1→6; plate and mug nodes have no prerequisite. Drawer and mug execute concurrently at the first gate call. Handoff synchronizes arms A and B. Node 7 does not create a seventh classifier class or call. Early veto or physical failure can prevent later calls.](figures/v05/fig02_task_dag.png)

![Figure 3. Classification and authorization are different operations. The seven outputs arise from active-phase/command-match labeling. The fixed canonical runtime instruction is “Set the table.” The learned class neither chooses arbitrary actions nor supplies low-level control. A prediction matching the last completed phase can authorize the scheduled successor; class 0 always rejects. The numeric completed-phase maximum is schedule-specific and excludes the parallel mug node.](figures/v05/fig03_progress_gate_semantics.png)

![Figure 4. Deterministic recovery and the combined physical perturbation envelope. Recovery comparisons use seeds 2001–2100; severity comparisons use a different matched block, 3001–3100. Error bars are archived marginal 95% Wilson intervals, not paired-effect intervals. Direct-only and cautious-only replace registry contents; they do not isolate ranking. Joint scaling prevents factor-specific causal attribution.](figures/v05/fig04_recovery_physical_robustness.png)

![Figure 5. Offline accuracy does not guarantee correct closed-loop authorization in this bounded evaluation. Checkpoint 2026 has the highest strong-contrast offline accuracy (80.38%) yet, like every fixed checkpoint, completes 0/30 strong episodes. All models complete 30/30 clean and moderate episodes. The first-veto histogram is episode-level (denominator 30), not the conditional probability of rejection at each reached boundary. Panel comparisons share fixed checkpoint identities but not offline and online trajectory populations.](figures/v05/fig05_offline_closed_loop_robustness.png)

![Figure 6. Useful-veto Experiment A distinguishes valid acceptance from invalid rejection. Both learned panels accept all observed states; the text constant rejects all states. The deterministic drawer monitor separates the visible B3 prerequisite, but is not applicable at B5. Counts are per checkpoint, not pooled predictions. B5 invalidity can be partially visible or history-dependent and is not identical to inevitable downstream failure. The full-assignment primary inferential statistics remain withheld because of technical missingness.](figures/v05/fig06_valid_invalid_monitoring.png)

![Figure 7. Registered five-checkpoint contrast replication. Each checkpoint has clean/moderate success 30/30 and strong success 0/30. Strong-minus-clean effects are −100 pp, nominal Tango 95% CI [−100, −77.297321]; each raw exact McNemar p=1.862645149230957e−9 and Holm-ten p=1.862645149230957e−8. Moderate effects are 0 pp, CI [−11.351339, +11.351339], raw/adjusted p=1. Panels A/C intentionally repeat rates and veto locations from Figure 5; the scientific focus here is the complete paired inferential family, not the offline/online mismatch. The checkpoint panel is fixed, not a model population.](figures/v05/fig07_five_checkpoint_contrast.png)

![Figure 8. Cross-experiment synthesis, not a universal theorem. In Experiment B, the unchanged executor completes all matched clean/moderate episodes, whereas a gate-only strong-contrast observation causes every fixed checkpoint to stop all 30 episodes. Experiment A separately shows authorization of every observed physically invalid B3/B5 state. These are different interventions and populations. No unavailable physical transition after a veto is imputed, and eventual failure is not assumed for every invalid Experiment-A state.](figures/v05/fig08_cross_experiment_summary.png)

![Figure 9. Sixteen archived frames from historical seed 1001, run 119f0c7b9331, the first successful episode in the frozen 1001–1010 demonstration order. All panels belong to one nominal-condition deterministic-executor episode; nominal condition does not mean recovery-free. Drawer opening and mug manipulation occur concurrently. Panel m follows the logged spoon-placement correction shown in Figure 11. The terminal independent evaluator records full task success and one recovery attempt. These are 256×256 decoded overhead frames, not synthesized intermediate states or final learned-gate study frames. Command-phase labels do not independently certify physical contact.](figures/v05/fig09_nominal_sequence.png)

![Figure 10. Twelve archived overhead frames from the same historical seed-1001 episode, selected deterministically within successive recorded controller phases. Labels identify commanded phases, not contact labels inferred from appearance. The final episode evaluator reports handoff_complete and B_retains; per-frame contact certification is not recorded. The 2 Hz, 256×256 source limits visibility of dual contact and the instant of transfer. No missing contact state is invented. This illustration is distinct from readiness and dwell statistical populations and from the corrected learned-gate studies.](figures/v05/fig10_handoff_sequence.png)

![Figure 11. Twelve archived frames from the first successful recovery-bearing episode in the frozen historical demonstration order, seed 1001. At 96.3 s the recorded RGB verification detects spoon_outside_goal and selects arm_B_direct_table_regrasp, attempt 1 of a maximum 2. Correction is followed by visual reverification and recovery_succeeded at 109.8 s, then fork manipulation and independently scored final success. Panel c precedes the verification event; panel d is the first saved observation after its trigger. The exact event instant is not rendered as an invented image. This historical registry implementation is descriptive, not an additional recovery experiment or evidence of learned recovery.](figures/v05/fig11_recovery_sequence.png)

![Figure 12. Three real boundary images from the first original Experiment-A source seed, 11001, at B3. Panel a is the common pre-intervention valid state; panels b and c are parallel equal-duration branches, not sequential states of one branch. The sham retains drawer validity, whereas disturbance removes the drawer-open prerequisite while completed symbolic IDs remain [1,7,2]. All five learned gates accept both observed authorization states. The deterministic B3 drawer monitor accepts the sham and rejects the disturbed state. Physical status derives from archived predicates, not visual annotation; one example does not supply the population denominator. Only saved before/after images are available; no motion between them is fabricated.](figures/v05/fig12_invalid_state.png)

<!-- END FIGURES_V05 -->
