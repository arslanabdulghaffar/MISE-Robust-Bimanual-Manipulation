# MISE: A Simulation Study of Constrained Vision–Language Progress Gating for Bimanual Manipulation

**Authors and affiliations:** [AUTHOR INPUT REQUIRED — Confirm full names, authorship order, institutional affiliations, and affiliation mapping.]

**Corresponding author:** [AUTHOR INPUT REQUIRED — Confirm name, institutional address, and contact email.]

Author-review draft v0.4, 2026-09-30; evidence frozen at `bbb4d8803c431d1048e3f014aab701ea78c98f79`. Not publisher-formatted or submission-ready. Stable evidence identifiers are retained for cross-version review; the [inventory](author-review-inventory-v0.4.md) distinguishes main and supplementary assets and outstanding author inputs.

## Abstract

Reliable multi-step bimanual manipulation requires distinguishing learned progress estimates from executable transitions and verified physical outcomes. We study this distinction in MISE, a simulation-only framework combining a task-specific vision–language progress gate, a validated task directed acyclic graph, deterministic camera-guided bimanual skills, online checks, bounded recovery, and independent physical evaluation. The learned component authorizes registered progress; it neither generates the task graph nor controls motor trajectories. Evaluation separates offline classification, boundary authorization, and physical task completion on one table-setting task. Across five frozen fits, mean record accuracy was 97.333% on 24 fresh, success-conditioned source trajectories. In a separate clean matched study, the ungated executor, structural gate, and each learned gate succeeded on the same 47 of 50 environments, with no learned-gate rejections. This establishes observed compatibility, not a clean task-success advantage or statistical equivalence. A targeted gate-input contrast study using one frozen checkpoint reduced completion from 29/30 under clean input to 0/30 under strong contrast. A lagging phase estimate caused every strong-condition episode to stop before handoff execution, while controller perception remained unchanged. Independent scoring also exposed handoff-certification failures despite symbolic completion. Historical recovery evidence supports task-specific corrective benefits but not general recovery efficacy; a separate dwell intervention failed its primary confirmatory criterion. These findings demonstrate an inspectable separation of learned authorization and deterministic execution, and show why high offline accuracy cannot substitute for closed-loop physical evaluation. They do not establish broad task generalization, real-robot robustness, or learned low-level control.

## Keywords

Vision–language robotics; Bimanual manipulation; Task-progress estimation; Constrained execution; Robot failure recovery; Hybrid robotic systems; Simulation-based evaluation.

## 1. Introduction

Language-conditioned robotic manipulation admits several distinct roles for learning. A model may produce motor actions, select a skill, generate an executable program, or assess whether execution remains consistent with an instruction. RT-2 and OpenVLA exemplify learned action generation; SayCan grounds language-model skill selection in robotic affordances; and DoReMi monitors plan–execution alignment to support correction. These roles confer different decision authority and require different evidence of success. In particular, recognizing a task phase is not equivalent to selecting a physically feasible motion, and authorizing a symbolic transition does not establish that the preceding manipulation has succeeded. [Brohan et al., 2023](#r01), [Kim et al., 2025](#r02), [Ahn et al., 2023](#r07), [Guo et al., 2024](#r14).

Bimanual manipulation makes this distinction consequential. Learned systems such as ACT/ALOHA, Mobile ALOHA, and RDT-1B address coordinated motor behavior, including interactions in which the relationship between the arms matters to task completion. MISE examines a different, narrower setting: two simulated arms execute registered deterministic skills, while a task-specific vision–language classifier is permitted only to authorize progress through a constrained task. In its table-setting task, placing a spoon at the requested location and completing a genuine arm-to-arm transfer are separate requirements. An execution trace can therefore appear symbolically complete yet fail an independently evaluated contact-history predicate. [Zhao et al., 2023](#r04), [Fu et al., 2025](#r05), [Liu et al., 2025](#r06); [M1](#m1), [M5](#m5), [M7](#m7).

This paper asks what a learned progress gate changes when attached to an executor that can already perform the canonical task without it. The question is not whether hybrid architectures or feedback are new: grounded skill selection, constraint-based planning, and execution monitoring are established approaches. Rather, the question concerns the relationship between three endpoints within an inspectable implementation: offline controller-phase classification, acceptance of a registered transition, and independently scored physical completion. MISE's ungated control is essential to this distinction, because success after adding a learned component does not by itself demonstrate a contribution from that component. [Ahn et al., 2023](#r07), [Curtis et al., 2025](#r11), [Guo et al., 2024](#r14); [M7](#m7), [M10](#m10).

MISE separates a learned RGB/text progress classifier from a rule-based task graph, deterministic camera-guided manipulation, online checks, bounded correction motions, and an independent physical evaluator. The classifier neither constructs the graph nor produces joint commands. At registered preparation boundaries, a fixed rule interprets its output together with execution history; accepted predictions permit the deterministic executor to proceed, while other predictions terminate authorization. Privileged object and contact state is reserved for physical scoring and integrity analysis rather than supplied to this decision path. This separation permits a targeted intervention on the gate's visual input without changing the controller's own camera observations. [M1](#m1)–[M5](#m5), [M8](#m8).

The central hypothesis is as follows: **within a fixed bimanual manipulation task, a learned vision–language progress gate can be compatible with nominal constrained deterministic execution, but high offline classification accuracy is insufficient to establish reliable physical completion: the tested strong-contrast shift at the gate can block otherwise executable transitions, while independent physical verification can reject symbolic completion.** This is the retrospective organizing hypothesis of the paper. Prospective commitments, where present, belong to the individual frozen study protocols, not to a newly claimed preregistration of the entire research sequence. [M6](#m6)–[M10](#m10).

The paper makes four contributions:

1. **An explicitly constrained hybrid execution architecture.** We specify the interfaces and decision authority linking a task-specific vision–language progress classifier, a validated rule-based DAG, deterministic camera-guided bimanual skills, online verification, bounded registered recovery, and independent physical evaluation. The contribution is the implemented integration and its disclosed limits, rather than a new general planning or control algorithm. [M1](#m1)–[M5](#m5).
2. **A traceable evaluation separating learning, authorization, and physical completion.** The evidence links a corrected training and split audit, five frozen model fits, 24 fresh represented source trajectories, and 350 clean closed-loop episodes across 50 matched environments. The analysis distinguishes classification accuracy from accepted transitions and task success; identical observed clean outcomes are not presented as an improvement due to the learned gate. [M6](#m6), [M7](#m7), [M10](#m10).
3. **A controlled analysis of a gate-induced visual failure boundary.** A predeclared, single-checkpoint study comprises 120 episodes across 30 matched environments and isolates contrast changes to the gate input. Motivated by an earlier offline weakness, it connects classifier behavior to authorization failures without conflating those failures with corruption of deterministic controller perception. It is not an unselected test of all visual shifts. [M8](#m8).
4. **An archived analysis of the benefits and limits of bounded recovery.** Matched nominal recovery comparisons, candidate-registry restrictions, physical-perturbation studies, and a separate handoff-intervention confirmation document distinct aspects of deterministic correction. The analysis retains negative evidence and retrospective provenance limitations rather than treating recovery selection or readiness detection as a general guarantee of task success. [M9](#m9), [M10](#m10).

The scope is one registered task family with two simulated SO-101 arms, primitive objects, calibrated visual fiducials, and bounded scene randomization. The paper does not establish general language understanding, learned full-task motor control, broad object or scene transfer, formal safety, or real-robot performance. Its strongest claim concerns the audited relationship between restricted learned authorization and independently evaluated execution, not the superiority of the resulting system over generalist robot policies. Section 2 locates this relationship within prior work; Section 3 specifies the framework and the boundaries needed to interpret its frozen evidence. [M1](#m1), [M10](#m10).

## 2. Related Work

### 2.1. Learned action generation and bimanual manipulation

RT-2 transfers a vision–language model into robotic control by representing actions as tokens, whereas OpenVLA provides an open vision–language–action policy with adaptation across robotic settings. The later π0.5 system includes learned high-level subtask prediction as well as low-level action generation. Thus, neither a hierarchy nor the combination of language and visual input distinguishes MISE from existing VLA research. The relevant distinction is its output authority: MISE predicts one of seven controller-phase classes, and a separate fixed rule decides whether a registered deterministic skill may proceed. It does not learn the motor policy or the task decomposition. [Brohan et al., 2023](#r01), [Kim et al., 2025](#r02), [Black et al., 2025](#r03); [M1](#m1), [M2](#m2).

ACT/ALOHA learns joint-action chunks for fine-grained bimanual manipulation, with temporal ensembling used during execution. Mobile ALOHA extends imitation learning to coordinated arm and mobile-base behavior, while RDT-1B uses a diffusion-based policy for language-conditioned bimanual motor prediction. These methods include real-robot evaluations and operate in a different control regime from MISE's fixed-base simulated skills. MISE's earlier local full-task ACT smoke tests are development records, not an adequately evaluated implementation of a competitive learned-policy baseline; they cannot support a ranking against ACT or its successors. [Zhao et al., 2023](#r04), [Fu et al., 2025](#r05), [Liu et al., 2025](#r06); [M10](#m10).

### 2.2. Hierarchical planning, executable constraints, and hybrid control

SayCan combines language-model preferences with learned skill affordances to ground high-level sequencing. Code as Policies generates programs that compose perception and control interfaces, while VoxPoser translates language into spatial value maps used by motion planning. These approaches assign language models planning or program-generation authority that MISE deliberately does not assign to its classifier. MISE's bounded parser constructs a registered task graph, and the executor checks that its specialized execution order can honor that graph. Its learned component only supplies a phase prediction to the authorization rule. Language-guided table setting and disturbance-responsive execution also appear in VoxPoser, so neither is a standalone novelty claim here. [Ahn et al., 2023](#r07), [Liang et al., 2023](#r09), [Huang et al., 2023b](#r10); [M1](#m1), [M2](#m2).

PRoC3S combines language-model proposals with continuous constraint satisfaction for long-horizon tasks. PDDLStream integrates symbolic planning with black-box sampling procedures, and behavior-tree approaches provide reactive planning and acting through explicit conditions. These precedents address richer forms of search or reactivity than checking one registered MISE graph and choosing among predefined corrections. Consequently, graph validation in MISE should be read as structural and executor-compatibility checking, not as general task-and-motion planning, a proof of geometric feasibility, or a guarantee of collision-free execution. [Curtis et al., 2025](#r11), [Garrett et al., 2020](#r12), [Colledanchise et al., 2019](#r16); [M1](#m1), [M4](#m4).

### 2.3. Feedback, failure monitoring, and recovery

Inner Monologue feeds execution-related feedback into language-model planning. DoReMi generates constraints and checks them during skill execution, using detected plan–execution misalignment to trigger replanning. DoReMi is therefore a particularly close conceptual comparator, but its within-skill monitoring differs from MISE's learned gate at preparation boundaries. A rejected MISE prediction stops authorization; it does not cause the classifier to generate a revised plan or a corrective motor sequence. Camera-based endpoint checks and deterministic recovery are separate mechanisms. Prior monitoring should not be characterized as uniformly restricted to end-of-skill checks. [Huang et al., 2023a](#r08), [Guo et al., 2024](#r14); [M2](#m2)–[M4](#m4).

REFLECT summarizes robot experience for failure explanation and correction. Its evaluated simulation correction and its diagnosis of real-world failure recordings must be distinguished: the latter is not evidence of autonomous real-robot correction in that study. The B2FF preprint instead recovers a frozen VLA policy using a trained selector over pre-imagined visual milestones; a frozen action generator does not make that recovery mechanism training-free. MISE neither generates open-ended failure explanations nor selects visual milestones to condition learned recovery actions. It selects registered corrections using disclosed deterministic rules, and independently measures physical outcomes. These differences in observations, triggers, and control authority preclude an unmatched numerical comparison of recovery effectiveness. [Liu et al., 2023b](#r13), [Shin et al., 2026](#r15); [M4](#m4), [M5](#m5).

### 2.4. Robustness and simulation-based evaluation

LIBERO studies knowledge transfer for lifelong robot learning, VLABench evaluates language-conditioned manipulation with long-horizon reasoning demands, and RoboTwin 2.0 provides bimanual data generation and evaluation with extensive domain randomization. These works offer task and variation coverage beyond MISE's single registered task. RoboTwin's feedback-guided demonstration-code repair also concerns a different stage from runtime recovery of MISE's controller; it is neither evidence that MISE introduced bounded repair nor an interchangeable recovery baseline. MISE contributes a narrower matched intervention: it changes the learned gate's input while holding the deterministic execution pathway fixed. [Liu et al., 2023a](#r18), [Zhang et al., 2025](#r19), [Chen et al., 2026](#r20); [M8](#m8).

SIMPLER evaluates simulation alignment through paired comparisons with real-world robot-policy behavior. MISE has no corresponding real-world validation. Its matched environment seeds support attribution within the specified simulator and task, not a claim that measured success or failure rates transfer to hardware. Likewise, multiple images from one trajectory, multiple commands attached to one image, and several checkpoints evaluated on the same environments are repeated observations with different dependence structures, not interchangeable independent trials. These distinctions motivate separate reporting of offline classification, episode-level authorization, and physical completion. [Li et al., 2025](#r17); [M6](#m6)–[M8](#m8), [M10](#m10).

### 2.5. Efficient deployment and measurement boundaries

SmolVLA combines a compact vision–language component with learned continuous action chunks and asynchronous inference/execution. Its efficiency question differs from timing a small progress classifier above deterministic skills. OpenVINO's Benchmark Tool documentation specifies component-level inference measurements and settings that can exclude input preparation; such measurements do not establish a robot's sensing-to-action latency or task throughput. MISE retains historical Intel CPU, integrated-GPU, and NPU measurements for a legacy classifier, but these do not validate the corrected five-checkpoint family on those devices or establish an end-to-end real-time manipulation system. No cross-paper speed ranking is claimed. [Shukor et al., 2025](#r21), [Intel, 2024](#r22); [M10](#m10).

## 3. Method / Proposed Framework

### 3.1. Task and information boundaries

The task is a registered table-setting sequence in MuJoCo with two simulated SO-101 arms. Arm A opens a passive drawer, places a plate at the table center, retrieves a spoon, transfers it to arm B, and places a fork to the left of the plate. Arm B places the transferred spoon to the right and a mug in the upper-right goal region. The scene uses primitive object geometry and calibrated colored fiducials. Nominal initialization applies bounded object-position jitter and small mass/friction changes before control begins; this initialization is distinct from prohibited direct object manipulation during controller execution. MuJoCo supplies the simulation engine, not external validation of the task's physical realism. [Todorov et al., 2012](#r24); [M1](#m1), [M7](#m7).

The framework assigns separate observations and authority to each component. The gate receives a rendered overhead RGB image and a command. The deterministic controller uses camera detections, robot joint state, calibrated geometry, and its command history to parameterize registered motion. The evaluator may inspect privileged object poses, velocities, and contacts, but its scoring output is not supplied to the gate or the controller. This is a logical information boundary within the simulation process, not an enforced security boundary. [M1](#m1)–[M5](#m5), [M7](#m7).

| Component | Inputs used in the reported execution path | Permitted output / authority |
| --- | --- | --- |
| Progress classifier | Single overhead RGB image; bounded command text | Seven-class phase prediction and recorded confidence; no motor command or graph generation |
| Graph validation and authorization | Parsed registered task, dependency structure, completed-step IDs, predicted phase | Validate supported execution and accept or reject the next preparation boundary |
| Deterministic skill controller | Calibrated RGB detections; robot joints/kinematics; action history | Registered joint-target trajectories and gripper commands |
| Online verification and recovery | Implemented image checks; controller history; finite candidate metadata and budgets | Record endpoint checks; select a registered correction or terminate |
| Independent physical evaluator | Privileged simulation poses, velocities, and contacts | Physical predicates and score only; the runner combines these with controller completion, without control feedback |

The command passed to the gate in the principal closed-loop studies is “Set the table.” The bounded parser also supports explicit registered instructions, but this implementation scope should not be confused with a benchmark of arbitrary language comprehension. In particular, the gate's text encoder and the rule-based parser are distinct components with different responsibilities. [M1](#m1), [M2](#m2), [M7](#m7), [M8](#m8).

### 3.2. Registered task graph and specialized execution

Let $G=(V,E)$ denote the parsed DAG. For the goal-only canonical command, its seven nodes are drawer opening (1), plate placement (2), spoon retrieval by A (3), handoff from A to B (4), spoon placement by B (5), fork placement by A (6), and mug placement by B (7). Its prerequisite edges are

$$
E=\{(1,3),(3,4),(4,5),(1,6)\}.
$$

Plate and mug placement have no dependency edges in this goal-only graph. Explicit sequential commands may impose additional ordering; the graph above should not be interpreted as the graph for every supported command. Graph validation checks identifiers, dependency references, and acyclicity, while full-task validation requires the registered skill/arm/object/target signatures and compatibility with the executor's supported order. These are structural checks rather than a runtime proof of physical feasibility. [M1](#m1).

The specialized controller prepares the registered sequence $(1\parallel7),2,3,4,5,6$, where the first group overlaps drawer opening by A with mug placement by B. The handoff uses both arms. A later registered overlap parks B while A handles the fork; it is not an additional manipulation node. This schedule is not a generic online DAG scheduler, and graph independence alone does not establish arbitrary collision-free parallelism or a measured speed advantage. The learned gate is consulted at six preparation boundaries corresponding to phases 1–6; the parallel mug node has no separate learned decision. [M1](#m1), [M2](#m2).

### 3.3. Task-specific learned progress classifier

Write the classifier as $z=f_\theta(I,u)\in\mathbb{R}^7$, with predicted class $p=\arg\max_k z_k$. A native 256×256 overhead RGB image is resized bilinearly to 128×128, scaled to $[0,1]$, and normalized using ImageNet channel statistics. A ResNet-18 visual backbone supplies a 512-dimensional pooled representation, which is projected to 256 dimensions. Command text is lowercased and tokenized with a fixed vocabulary, padding, and an unknown-token symbol, with a maximum of 24 tokens. Its 96-dimensional token embeddings are mask-mean-pooled and projected to a 96-dimensional text representation. Concatenated visual and text features enter a fusion multilayer perceptron with a 256-dimensional hidden representation and seven output logits. GELU activations, layer normalization, and training-time dropout are used as specified in the implementation. [He et al., 2016](#r23); [M2](#m2).

Class 0 is the dataset's WAIT label; classes 1–6 correspond to the execution phases defined above, with phase 1 covering the registered drawer/mug preparation. There is no separate output class for mug node 7. Supervision comes from the saved controller's active-step ID. Broad task commands and commands compatible with that phase receive the phase label; incompatible command/image combinations receive class 0. These are operational controller-phase labels, not independent annotations of optimal next actions, grasp security, or physical completion. The text representation is order-insensitive after tokenization and truncation because it uses mean pooling. The network receives neither robot joints, temporal image history, nor the DAG. [M2](#m2).

The corrected frozen training protocol uses ImageNet initialization, weighted cross-entropy with class weights derived only from training records, AdamW with learning rate $2\times10^{-4}$ and weight decay $10^{-4}$, cosine learning-rate annealing, batch size 128, and 12 epochs without augmentation. Checkpoints are selected by maximum validation macro recall, retaining the earlier epoch on ties; test performance is not a selection criterion. Five training seeds share a fixed trajectory split: 20 training, five validation, and four represented test trajectories. An earlier failed source trajectory is absent from the test examples, and the original test split had already been inspected. An earlier implementation's use of global class counts in loss weighting was corrected; correction does not make that previously used test split pristine. [M6](#m6).

### 3.4. Boundary-level skill authorization

The learned prediction is interpreted by a deterministic rule, rather than directly selecting an arbitrary skill. Let $e\in\{1,\ldots,6\}$ be the eligible phase at the next registered preparation boundary, and let $C$ be the set of completed symbolic node IDs. Define

$$
c(C)=\max\bigl(C\cap\{1,\ldots,6\}\bigr)
$$

when that intersection is nonempty. Authorization is

$$
A(p,e,C)=\mathbf{1}\{p=e\;\lor\;[c(C)\text{ is defined and }p=c(C)]\}.
$$

The second branch permits a prediction of the completed execution phase to authorize its registered successor, supplied by the validated graph and specialized executor. Here “latest completed phase” means the maximum completed ID restricted to 1–6; it is not a general definition of recency for an arbitrary DAG. Node 7 is excluded from this calculation. Consequently, an accepted gate decision does not necessarily mean that the classifier predicted the next skill exactly. [M2](#m2), [M7](#m7).

Prediction 0 or any other unaccepted phase causes immediate termination of authorization. Although the dataset calls class 0 WAIT, deployment does not implement a waiting loop, repeated inference, or recovery from that rejection. Softmax confidence is recorded but not thresholded. Gate calls occur only when preparing a new registered phase; correction segments within a phase do not receive additional gate calls. The ungated control omits this rule, whereas the structural control returns the eligible phase by construction. The latter is an interface control, not an oracle with learned or privileged physical competence. [M2](#m2), [M7](#m7), [M8](#m8).

### 3.5. Deterministic camera-guided manipulation and online verification

After authorization, calibrated detections of colored fiducials determine object positions and, where required, utensil orientation. Robot-only inverse kinematics and smooth quintic interpolation convert registered geometric motion programs into joint targets. The low-level skill trajectories and gripper commands are deterministic; the progress classifier supplies neither their coordinates nor their timing. Images are used at preparation and verification points, not as a continuous visual-servoing signal throughout every trajectory segment. Dynamic privileged object state is not used to generate the controller's targets. [M3](#m3).

Online checks are endpoint-specific. Drawer opening is checked through visually estimated handle displacement; plate and mug placement use a 20-mm planar goal tolerance. Spoon and fork placement use a 25-mm planar tolerance and a 20-degree axis tolerance. These checks are based on the controller's calibrated image detections. Crucially, the pick and handoff branches record a commanded presentation or transfer transition; they do not certify successful acquisition or physical arm-to-arm transfer. Marking those symbolic steps complete therefore cannot replace the independent evaluator described below. [M3](#m3), [M5](#m5).

### 3.6. Bounded deterministic recovery

Recovery is distinct from learned authorization. Failed spoon or fork placement checks can invoke registered corrections using the current image estimates. The default registry contains a direct and a cautious spoon regrasp for arm B and an oriented fork correction for arm A. Drawer, plate, and mug verification failures terminate this registered controller rather than invoking a general recovery planner. No persistent recovery memory is supplied in the principal frozen gate studies. [M3](#m3), [M4](#m4), [M7](#m7), [M8](#m8).

For a candidate $r$, the supervisor uses declared success estimate $s_r$, duration $t_r$, and nonnegative additional cost $b_r$ to rank admissible candidates by

$$
J(r)=\frac{t_r+b_r}{s_r}.
$$

Candidates must be registered, have positive evidence count, meet the required arm assignment and success threshold, satisfy declared feasibility/constraint-preservation flags, and fit within the remaining episode-time budget. Replanning candidates additionally require a stable-for-replan monitor state. Ties are resolved by higher declared success estimate and then candidate name. The controller excludes already attempted candidates; the supervisor allows at most two attempts per step and uses a 180-s episode budget. The finite registry can impose a tighter effective bound, as only one default fork correction is available. [M4](#m4).

The default success estimates and feasibility/preservation flags are supplied metadata, not outputs of a trained recoverability predictor or online geometric proof. The cost rule is a disclosed selection heuristic, not an established optimal policy. “Adaptive” denotes selecting and parameterizing an available correction from current evidence; the correction motions themselves remain predefined. A valid graph, an admitted recovery candidate, and a physically successful outcome are therefore separate propositions. [M4](#m4), [M9](#m9).

### 3.7. Independent physical evaluation

The evaluator uses privileged simulation state to score requirements that the online image checks do not establish. Drawer opening must reach at least the configured fraction for a dwell interval and include the required arm-A interaction. Each placed object must be within its 20-mm goal region and configured height range, supported by the table, free of arm contact, and stable for 1 s; linear and angular speed limits are 0.02 m/s and 0.10 rad/s. Mug tilt is limited to 15 degrees and utensil-axis error to 20 degrees. Object-specific heights and the remaining scene parameters are retained in the evaluator configuration. Notably, the physical evaluator's 20-mm utensil radius is stricter than the controller's 25-mm camera-derived planar placement tolerance; both are expressed in world coordinates. [M5](#m5).

Retrieval and handoff are history-dependent predicates. Both utensils must originate in the drawer and be observed in an unsupported grasp during retrieval. For the spoon, handoff certification requires an unsupported A-only grasp, a both-arm grasp stage, and B-only retention for 1 s. A qualifying grasp requires contacts from both fixed and moving gripper jaws above the implementation's force cutoff. Before certification, support from a non-arm surface or loss of qualifying contact interrupts the relevant handoff progression. Once certified, the transfer history is latched; subsequent placement does not revoke it. A correct final spoon location alone cannot satisfy this transfer certificate. [M5](#m5).

Let $D$ denote controller completion, $P$ the evaluator's conjunction of physical predicates and absence of evaluator violations, and $F$ a controller failure, runner exception, or detected forbidden object write. The episode endpoint is

$$
S=D\land P\land\neg F.
$$

Physical scoring includes collision, timeout, object-loss, reset, and sampling-integrity checks, together with declared scene/contact-validation configuration flags. These flags and predicates specify the simplified simulation evaluation; they are not hardware certification or formal safety guarantees. The runner's direct-write audit compares the free-joint position values of four movable objects immediately before and after the controller advances, before physics stepping. It does not audit every possible simulator mutation, and it excludes intentional pre-policy initialization. The evaluator's 180-s timeout and the runner's separate 7,500-control-step limit also have different roles and are not a single universal scheduler deadline. [M5](#m5), [M7](#m7), [M8](#m8).

### 3.8. Frozen evidence design and interpretation

The evaluation distinguishes model-fitting variability, offline trajectory variation, and physical environment variation. Beyond the fixed training split, the fresh offline set represents 24 successful source trajectories from 25 collection attempts; it is not a sample of all attempted physical outcomes. Multiple images and command variants from each source retain their shared trajectory identity. Offline shifted-input tests reuse these trajectories under specified transformations. Thus, neither the record count nor the number of model/condition combinations is the number of independent task trajectories. [M6](#m6), [M8](#m8), [M10](#m10).

The clean closed-loop design crosses 50 environment seeds with seven variants: an ungated executor, the structural control, and five frozen learned gates, yielding 350 episodes. Variants share the environment initialization for each seed. The targeted contrast design separately crosses 30 environment seeds with four variants: ungated execution and one checkpoint under clean, 0.5-factor, and 0.25-factor contrast. The PIL `ImageEnhance.Contrast.enhance` operation is applied to a separate copy of the native gate RGB array before the unchanged resize and normalization. Controller localization, online verification, recovery, and physical scoring retain their original inputs and implementation. The targeted study was motivated by the retained offline scan; it tests a specified weakness of one checkpoint, not general robustness across all five models or arbitrary camera changes. [M7](#m7), [M8](#m8).

Supporting recovery studies use a separate matched 100-seed nominal block to compare disabled recovery, bounded blind retry, and the default adaptive registry. Additional direct-only and cautious-only conditions replace the entire candidate registry, including removal of the default fork correction, so they do not isolate the ranking rule. A distinct physical-perturbation block reuses 100 seeds at four severities, jointly scaling position offsets and mass/friction deviations from nominal. It therefore tests a combined perturbation envelope, not separate causal effects of those physical variables. These earlier comparisons retain their retrospective chronology and source-version qualifications. [M9](#m9).

A separate research-only handoff study distinguishes a proprioceptive diagnostic from an intervention. The diagnostic is the population standard deviation (`ddof=0`) of the actual receiver-gripper joint position over the final ten samples of the original receiver-grasp segment, compared with a frozen threshold of 0.003489705660270892. The intervention is a fixed 1-s closed-gripper hold after that segment and before donor release, without regrasping, repositioning, or a second readiness test. The confirmatory design compares baseline, always-dwell, and threshold-gated-dwell variants on 100 matched seeds at twice nominal perturbation severity; the gated variant inserts the hold only above the threshold. Its primary comparison is gated versus baseline certified handoff on the common reached-handoff seed set, while full-task success retains all 100 seeds. This diagnostic is not the vision–language gate, and the dwell intervention is not part of the production controller or the later gate studies. [M9](#m9).

Episode-level comparisons use matched environment seeds as the unit of analysis. The frozen protocols specify success intervals, exact paired tests, and multiplicity families; repeated frames and gate calls do not enlarge that episode-level sample. Identical clean outcomes or nonsignificant paired tests cannot establish equivalence without an equivalence design. Historical recovery comparisons and candidate restrictions remain distinct from the later gate studies, and the separate readiness diagnostic must not be conflated with its dwell-intervention efficacy test. Source revisions, recorded exclusions, study chronology, and incomplete historical checkpoint binding remain part of the evidence interpretation. This design supports a bounded account of which component authorizes, executes, checks, or fails; it does not convert simulation evidence into broad deployment assurance. [M7](#m7)–[M10](#m10).

## 4. Experimental Setup

### 4.1. Simulation task, robot configuration, and physical scoring

All manipulation evidence considered here is simulation-only. Two fixed-base SO-101 arms execute the registered table-setting task in MuJoCo: opening a passive drawer, placing a plate and mug, retrieving two utensils, transferring the spoon from A to B, and placing the utensils in their goal regions. The seven-node goal-only DAG and six preparation phases are defined in Section 3.2. The classifier does not generate the DAG or joint commands. The principal closed-loop variants share the same deterministic camera-guided skills, verification rules, candidate recovery registry, and physical evaluator. The component table in Section 3.1 and Supplementary Table S1 identify each component's observations and authority; manual Figures 1–2 specify the information flow and the distinction between graph prerequisites and execution order. [M1](#m1)–[M5](#m5), [M7](#m7), [M8](#m8).

Nominal initialization independently samples planar offsets within ±6 mm for the plate/mug and ±3 mm for the spoon/fork, together with shared mass and friction scales in [0.97, 1.03] and [0.95, 1.05]. These changes occur before policy execution, followed by 300 physics-settling steps. The reported configuration uses 30-Hz control, 500-Hz physics, and a 7,500-control-step runner budget; the evaluator and recovery supervisor separately use their 180-s limits. Camera geometry, fiducial colors, primitive object shapes, and registered motions remain task-specific. No physical robot, unseen object family, or unrestricted scene population is included. [M1](#m1), [M7](#m7), [M8](#m8).

Primary full-task success requires controller completion and the independent evaluator's physical predicates, with no controller/infrastructure failure or detected prohibited object write. Placement, support, release, stability, drawer interaction, utensil retrieval, and contact-sequence handoff requirements are specified in Section 3.7. In the nonprivileged execution variants, dynamic object/contact truth is used for scoring, not controller targeting or learned gate input; the separate privileged visibility diagnostic is identified explicitly in Section 4.3. The integrity audit compares the four movable objects' free-joint positions immediately around controller advancement; it is not a universal mutation or safety audit. The evaluator can reject a sequence even when every symbolic step and final placement check has completed. [M5](#m5), [M7](#m7), [M8](#m8).

### 4.2. Learned gate, trajectory populations, and reproducibility

The learned component is the seven-class ResNet-18/text-fusion classifier of Section 3.3, with 11,415,623 trainable parameters. It receives one overhead RGB image and bounded command text, not joints, privileged state, or task-graph variables. The fixed original corpus contains 20 training, five validation, and four represented test trajectories, yielding 8,382/2,121/1,665 correlated image–command records and 2,794/707/555 unique images. Three command variants share each image. Test source seed 62001 failed collection and contributes no classifier examples; it is not a fifth represented test trajectory. Exact-identity audits found no cross-split overlap in trajectory IDs, image identities, or image/command pairs, but do not rule out perceptually similar trajectories. [M2](#m2), [M6](#m6), [N1](#n1).

Five frozen training seeds—42, 123, 2026, 3407, and 7777—use the same split and the corrected train-only class-weighted objective. All use the frozen 12-epoch AdamW schedule, batch size 128, no augmentation, and validation macro-recall checkpoint selection with earliest-epoch tie-breaking. Randomness and deterministic CUDA settings were fixed as recorded in the protocol. The historical loss had used global label counts, including validation/test labels; corrected training does not erase that contamination from the prototype or make the previously inspected test set pristine. Model-seed variability therefore measures sensitivity to repeated fitting on fixed data, not additional independent task environments. [M6](#m6), [N1](#n1).

The separate fresh holdout attempted all 25 prescribed source seeds 8001–8025 without replacement. Twenty-four successful trajectories are represented, with 3,360 images and 10,080 image–command records per checkpoint. Source 8024 failed independent task verification and is excluded by the unchanged success-conditioned builder, despite 124 otherwise sampleable frames. Its failure remains in collection accounting. No model was selected or retuned on this holdout, and exact overlap against the original splits was zero. Consequently, reported fresh classifier performance concerns successful source trajectories within the same task family, not all attempted executions. [M6](#m6), [N1](#n1).

### 4.3. Recovery, physical perturbations, and handoff interventions

The historical nominal recovery comparison uses 100 matched environment seeds 2001–2100 under disabled recovery, bounded blind retry, and default adaptive recovery. Additional direct-only and cautious-only conditions replace the whole default correction registry, also removing its fork candidate. These comparisons concern predefined deterministic corrections; no persistent recovery memory was supplied. Their original retained commit chronology does not establish pre-outcome preregistration. The source records have since been archived, without changing that inferential status. [M4](#m4), [M9](#m9), [N2](#n2).

A separate 100-seed block 3001–3100 evaluates severity 1×–4× by jointly scaling nominal position offsets and deviations of mass/friction scales from one. At 4×, position bounds become ±24 mm for plate/mug and ±12 mm for spoon/fork, with mass [0.88, 1.12] and friction [0.80, 1.20]. The same seed draws are reused across severities, giving 100 environments under four repeated conditions rather than 400 independent environments. A privileged diagnostic replaces only insufficient-visibility utensil detections with simulator-derived geometry; it is explicitly outside the nonprivileged execution architecture and is not a general perfect-perception baseline. Selected fork and handoff traces diagnose recorded failure subsets, not population failure frequencies. [N2](#n2), [N3](#n3).

Readiness development uses seeds 3001–3100 at 2× severity; frozen-threshold confirmation uses 5001–5100. The feature is the population standard deviation of the final ten actual receiver-gripper joint samples before donor release, with secure prediction at or below 0.003489705660270892. The later intervention inserts a fixed 1-s closed-gripper dwell, either whenever handoff is reached or only above that threshold. Dwell development uses 20 matched seeds 6001–6020; confirmation uses 100 seeds 7001–7100 and retains all seeds for full-task scoring. Its primary paired endpoint is certified handoff on the common reached-handoff population. Some numerical seed IDs overlap older, different-distribution development records; “new to this protocol” is appropriate, not globally never-used. Neither research-only intervention changes the production gate studies. [M9](#m9), [N4](#n4).

### 4.4. Offline shifts and matched closed-loop protocols

Offline robustness reuses the fresh holdout and five frozen checkpoints. There are 24 new conditions: three paraphrase sets, six visual families at three severities, and three brightness-plus-language-set 2 combinations. The clean baseline is reused rather than inferred again. Visual parameters, from mild to strong, are brightness factors 0.85/0.65/0.45, contrast 0.80/0.50/0.25, Gaussian blur radii 0.5/1.5/3 native pixels, Gaussian noise SD 5/15/30 in 8-bit levels, JPEG quality 70/40/15, and gray-square occlusion fractions 1/2.5/5% of image area. Transforms operate on decoded native 256×256 RGB before the fixed 128×128 preprocessing. Noise and occlusion are deterministic per image and share their underlying draws across severities. Language templates preserve task semantics but can contain unknown vocabulary; token mean pooling remains order-insensitive. These are specified bounded shifts, not arbitrary OOD. [N5](#n5).

The clean closed-loop study evaluates 50 seeds 9001–9050 under seven matched variants: ungated, structural callback control, and each of five learned gates. The structural control returns the eligible phase and has no privileged manipulation intelligence. All 350 episodes use the canonical command and unchanged adaptive recovery. Learned authorization accepts the eligible phase or the maximum completed ID in 1–6; WAIT 0 and other predictions stop execution. The offline pipeline uses stored JPEGs and batch 128, whereas closed-loop decisions use native rendered RGB and batch 1. These observation and decision populations must not be interpreted as interchangeable accuracy measurements. [M7](#m7), [N6](#n6).

The targeted contrast study independently uses 30 seeds 9101–9130 and only checkpoint 2026, specified before its outcomes. Four variants comprise ungated execution and the learned gate under clean, factor 0.5, and factor 0.25 contrast, totaling 120 episodes. Pillow contrast enhancement is applied only to a separate gate RGB array before unchanged preprocessing. Controller images, verification, recovery, and physical scoring remain unmodified. Raw-image, initialization, and common execution-prefix hashes support isolation; a rejection's unexecuted suffix is not imputed. No seed replacement, retraining, threshold tuning, or model reselection occurs. The offline scan motivated this particular intervention, so it is not an unselected survey of possible closed-loop shifts. [M8](#m8), [N7](#n7).

### 4.5. Statistical analysis, runtime, and provenance

Success proportions use Wilson 95% intervals with z = 1.959963984540054. These are marginal proportion intervals, not paired-effect intervals. Matched comparisons join by environment seed and report both-success, reference-only, candidate-only, and neither-success counts. With discordant counts b and c, the exact two-sided McNemar test is twice the smaller Binomial(b+c, 0.5) tail, capped at one; zero discordance gives p = 1. Effects are candidate-minus-reference percentage points. Holm adjustment applies to the prespecified ten learned-versus-control clean comparisons and separately to the two contrast-versus-clean comparisons. Historical recovery/candidate tests are explicitly exploratory raw tests, not retroactively preregistered comparisons. Dwell's primary endpoint is retained even though its efficacy criterion was not met. [M10](#m10), [N2](#n2), [N4](#n4), [N6](#n6), [N7](#n7).

Offline metrics report means and sample SD across five fitted models, and separately describe trajectory-level variation. Frames, command variants, model×trajectory cells, repeated conditions, and gate calls do not enlarge the independent trajectory/environment denominator. No frame-binomial significance tests or equivalence/noninferiority conclusions are drawn. Selected diagnostic traces receive descriptive counts rather than population-rate intervals. Timing summaries are descriptive repeated-call measurements, not independent-machine confidence intervals. [M10](#m10).

Recorded training and principal CUDA execution used an NVIDIA H100 NVL MIG 3g.47gb device. The clean-study provenance records Python 3.12.3, MuJoCo 3.13.0, NumPy 2.4.4, Pillow 12.2.0, PyTorch 2.14.0, torchvision 0.29.0, CUDA 13.0, and OSMesa rendering. Synchronized gate latency includes runtime preprocessing and actual first calls but excludes model loading and rendering; contrast preparation is timed separately. Historical Intel timing used one Windows 11 machine with Core Ultra 7 155H CPU, Arc integrated GPU, and AI Boost NPU under the recorded OpenVINO 2026.0 build. It measures a legacy exported classifier using 30 warmups and 300 calls on an already prepared input, not the corrected five-model system or a real robot. [N1](#n1), [N6](#n6)–[N8](#n8).

The v0.4 publication layouts use only evidence frozen at research HEAD bbb4d88. Publication scripts verify the frozen input bytes and write only new versioned paper outputs. Figure/table provenance records source paths, SHA-256 hashes, extraction fields, units, display transformations, and version; no new experiment or model inference is used. Manual diagram specifications have corresponding provenance. The earlier “local-only” warnings for archived recovery/ACT numerical records describe an older cutoff, not current availability; missing historical weight/source bindings remain disclosed. [M10](#m10), [N9](#n9).

## 5. Results

### 5.1. Recovery effectiveness

**Question.** Does bounded monitored recovery improve independently scored completion relative to disabled recovery or blind repetition, and how sensitive is the result to the available correction set?

**Observed evidence.** On 100 matched nominal environments, disabled recovery and blind retry each achieved 15/100 successes (15%; Wilson 95% CI 9.306–23.284%), compared with 96/100 for adaptive recovery (96%; 90.163–98.434%). Blind-to-adaptive transitions were (15, 0, 81, 4): 81 rescues, no lost baseline successes, a +81-percentage-point difference, and exploratory exact p = 8.2718061×10⁻²⁵. The disabled-to-adaptive table was identical. Direct-only and cautious-only registries achieved 86/100 (77.863–91.474%) and 93/100 (86.250–96.568%). Relative to adaptive, the corresponding raw paired p-values were 0.001953125 and 0.25. Table 2 supplies compact paired evidence, and Supplementary Table S2 retains the expanded estimates and tuples; Figure A shows the recovery context and perturbation boundary. [N2](#n2).

**Interpretation and limitation.** These records support a large task- and revision-specific benefit from registered monitored correction over the tested disabled/blind alternatives. They do not establish learned recovery, an optimal ranking rule, or superiority over every candidate registry. The restrictions alter the entire candidate set, and the three additional adaptive successes over cautious-only do not establish equivalence or a reliable advantage. Numerical records are now archived, but the comparison remains retrospective and the candidate-ablation record lacks a complete embedded source-hash map. [M9](#m9), [M10](#m10), [N2](#n2).

### 5.2. Robustness and failure boundaries

**Question.** How does performance change when the physical perturbation envelope expands, and does removing a particular visibility-triggered stop repair the task outcome?

**Observed evidence.** Success declined from 91/100 at 1× severity to 62/100, 31/100, and 12/100 at 2×, 3×, and 4×. Corresponding Wilson 95% intervals were 83.774–95.193%, 52.210–70.902%, 22.780–40.626%, and 6.999–19.812%. These are 100 base seeds reused across four conditions. At 4×, mutually exclusive failures included 35 unreachable-grasp stops, 41 insufficient-visibility stops, nine handoff-only deficits, one exhausted fork correction, and two combined fork-placement/handoff deficits. Together with 12 successes, these account for all 100 cases. Supplementary Table S3 reports the complete taxonomy; Figure A and its supplement show the severity boundary and failure composition. [N3](#n3).

The visibility-only privileged fallback was used in 0/4/26/41 episodes at the four severities, with 0/4/37/60 calls. Per-seed success outcomes remained unchanged at every severity, not merely their aggregate counts. In selected fork diagnostics, 36 severity×seed cases from 28 distinct seeds generated 36 scheduled corrections followed by 36 already-attempted rejections. The small orientation/timeout development comparison retained identical outcomes across its four variants: 3/10 at 3× and 1/10 at 4×. These selected diagnostics are not 72 independent failures or a successful recovery fix. [N3](#n3).

**Interpretation and limitation.** The measured recovery benefit is bounded by physical/kinematic and visibility limitations as the combined perturbation grows. Unchanged success after this diagnostic substitution does not show that perception is irrelevant or establish equivalence with perfect perception; downstream failures remain. Position, mass, and friction change together, and the 1× block is not the same seed population as the 96/100 recovery result. No broad object, scene, or hardware robustness follows. [M10](#m10), [N3](#n3).

### 5.3. Handoff failure mechanism and readiness signal

**Question.** What failure pattern appears in selected handoff traces, does a frozen proprioceptive signal predict certification, and does acting on that signal improve the independently scored outcome?

**Observed evidence.** Among 50 selected failed severity×seed cases representing 28 distinct seeds, 39 lacked receiver retention after donor release, eight showed retention without certification, and three never established the dual-grasp state. These are classifications of a selected historical trace set, not estimates of failure prevalence. Supplementary Figure B separates this taxonomy from the episode-level readiness distributions. [N3](#n3), [N4](#n4).

Frozen-threshold confirmation reached the receiver-grasp window in 93/100 environments. Against eventual handoff certification, the confusion counts were TP 56, FP 0, TN 27, and FN 10. Sensitivity was 56/66 = 84.848% (Wilson 95% CI 74.307–91.556%); specificity was 27/27 = 100% (87.544–100%); balanced accuracy was 92.424%. The prespecified point-estimate criteria passed, but the specificity interval does not establish population specificity above 90%. The raw confirmation file's stale development-only flag is retained and reconciled by the frozen protocol, exact seed block, and summary; it was not silently edited. [N4](#n4).

The diagnostic did not imply an effective intervention. In 20 development environments, always-regrasp achieved 0/20 handoff/task successes versus 14/20 baseline; gated regrasp achieved 12/20. Dwell development instead achieved 17/20 under either dwell policy versus 14/20 baseline, but the paired exact p-value was 0.25. In the frozen dwell confirmation, baseline, always-dwell, and gated-dwell certified 68/93, 72/93, and 73/93 handoffs, with Wilson 95% intervals 63.32–81.08%, 67.93–84.73%, and 69.10–85.62%. The primary baseline-to-gated table was (66, 2, 7, 18), giving +5.376 percentage points and p = 0.1796875: the confirmatory efficacy criterion was not met. Two baseline certifications were lost. Full-task outcomes retained all 100 seeds: 63/100, 70/100, and 68/100, respectively; the baseline-to-gated secondary p-value was 0.125. [N4](#n4).

**Interpretation and limitation.** Readiness discrimination and outcome-improving intervention are different findings. Gated dwell inserted 33 holds rather than 93 under always-dwell, but that reduction is not evidence of equivalent efficacy or faster completed tasks. The positive primary point estimate is neither confirmed benefit nor proof of no benefit. Finally, the selected historical retention patterns cannot establish the cause of later clean/contrast-study handoff deficits, for which equivalent segment traces were not retained. [M10](#m10), [N4](#n4), [N6](#n6), [N7](#n7).

### 5.4. VLA reproducibility on the fixed split

**Question.** Does corrected training yield consistent gate predictions across model seeds on the previously inspected test split, and what does that result say about learned control?

**Observed evidence.** All five fits achieved 100% accuracy, macro recall, and macro F1 on the same 1,665 records from 555 images and four represented test trajectories; each metric had 0 model-seed sample SD. Selected epochs were 2, 3, 2, 2, 2 for seeds 42, 123, 2026, 3407, 7777. In 555 broad-command different-phase-image interventions per model, original-label accuracy fell from 100% to 0%; matching, blocked, and paired instruction-switch scores were 100%. Figure C and Table 4 distinguish this fixed-split reproducibility from fresh-trajectory performance. No independent-frame confidence interval is attached. [N1](#n1).

Separate full-task ACT development candidates v1 and v2 each failed their single retained smoke on the same environment seed 63000 (0/1 each), despite controller-done status. Minimum validation action MAEs were 0.010068130 rad and 0.009804491 rad on 7,050 correlated validation observations; the smoke records showed no required drawer interaction, utensil retrieval, or certified handoff. This is negative development evidence, not a statistically adequate ACT comparison. Historical mug-only learned control succeeded in a distinct 10/10 study and must not be conflated with full-table learning. [N9](#n9).

**Interpretation and limitation.** The corrected gate is reproducible on a narrow, known test population and responds to the bounded modality interventions. Perfect scores do not establish broad language reasoning or learned motor competence. Four represented trajectories remain four regardless of repeated model fitting, and corrected objective construction does not retrospectively validate the contaminated prototype. ACT smoke files do not bind the evaluated checkpoint bytes, further limiting retrospective causal attribution to their saved training minima. [M10](#m10), [N1](#n1), [N9](#n9).

### 5.5. Fresh trajectory-level VLA generalization

**Question.** Does the fixed-split result extend to separately collected nominal source trajectories without retraining?

**Observed evidence.** Across five frozen models evaluated on 24 represented trajectories, mean record accuracy was 97.333333% ± 0.012935 percentage points sample SD; macro recall was 96.333079% ± 0.011560 points, and macro F1 was 96.925627% ± 0.012458 points. These SDs describe model variation, not trajectory confidence intervals. The 24 trajectory-wise model-mean accuracies ranged 96.860–97.749%, with trajectory SD 0.285 points. Every checkpoint had 0/24 completely error-free trajectories (Wilson 95% interval 0–13.80%). Handoff-class recall was 87.5% for each model. Figure C exposes model×trajectory structure; Table 4 supplies exact metrics and the source-failure denominator. [N1](#n1).

On 3,360 visual interventions per model, agreement with the original image's target phase label was 96.411% before replacement and 3.244% after substitution of a different-phase image, a 93.167-point mean drop. The target label was retained: the latter value is not accuracy against the replacement image's phase. Matching, blocked, and paired command-switch accuracies were 96.429%, 99.161%, and 96.423%. These are restricted diagnostic endpoints on the same source trajectories, not independent manipulation trials. [N1](#n1).

**Interpretation and limitation.** Fresh nominal performance is high but imperfect, superseding any claim of perfect fresh generalization. Failed source 8024 contributes no classifier examples, so the 24-trajectory population is success-conditioned. Shared source policy, scene, fiducials, adjacent images, and three commands per image constrain external validity. Neither 97.333% record accuracy nor the trajectory-perfect endpoint is a physical task-success rate. [M10](#m10), [N1](#n1).

### 5.6. Offline multimodal OOD robustness

**Question.** Which specified input shifts expose weaknesses hidden by near-identical clean model scores?

**Observed evidence.** Across the same 24 trajectories and five models, strong contrast produced the largest tested mean accuracy loss—37.028 percentage points below clean—leaving mean accuracy of 60.306% ± 12.502 model-seed SD points. Per-model accuracy ranged 48.641–80.377%; all 24 trajectory-wise model means fell below 90%. Strong blur achieved 80.067% ± 8.590 points, strong dimming 85.611% ± 5.235 points, and strong brightness-plus-language-set 2 achieved 78.992% ± 6.695 points. Language sets 1/2/3 yielded 97.071% ± 0.598, 91.329% ± 3.729, and 87.855% ± 4.733 points. Supplementary Figure D retains all tested levels, including small negative clean-minus-condition drops, instead of showing only unfavorable conditions. [N5](#n5).

Class-specific degradation was substantial: under strong contrast, mean recall for retrieval, handoff, and spoon placement was 8.899%, 21.510%, and 18.086%, while WAIT recall was 91.595%. Moderate contrast remained near clean at 97.575% mean record accuracy. Strong combined degradation exceeded the sum of its separate language and dimming losses by 0.615 points, a descriptive residual only. Model 2026—the later closed-loop checkpoint—had 80.377% strong-contrast accuracy; that value is not the five-model mean. [N5](#n5).

**Interpretation and limitation.** Clean agreement masks both model-specific and class-specific sensitivity. The findings concern six prescribed visual families and fixed paraphrase sets, not general camera or language robustness. No frame-based significance test or statistical interaction claim is made. Clean per-record predictions were not saved, so individual corrupted errors cannot be labeled newly induced; aggregate and per-trajectory differences remain available. Offline success-conditioned JPEG records and closed-loop raw-RGB boundaries are distinct populations. [M10](#m10), [N5](#n5).

### 5.7. Clean matched closed-loop VLA integration

**Question.** Does introducing the learned gate alter physical outcomes or execution relative to the deterministic controls in the nominal matched environment block?

**Observed evidence.** All 350 planned episodes completed. Each of the seven variants achieved 47/50 physical successes (94%; Wilson 95% CI 83.783–97.939%), with identical failed seeds 9004, 9007, 9043. Every learned-versus-control paired table was (47, 0, 0, 3), with 0-point difference and raw/Holm p = 1 across the ten-test family. The independent audit found matching action and post-physics state hashes between each learned variant and ungated execution on every seed. All variants completed all symbolic steps; the three failures had final placement checks satisfied but lacked handoff certification. They are not gate rejections. Figure E shows seed-level agreement, and Table 5 retains denominators and matched tests. [N6](#n6).

Each learned model made 300 decisions: 100 eligible-phase and 200 completed-progress acceptances, with zero rejections. The per-episode prediction sequence was 1, 1, 2, 3, 5, 5 for eligible phases 1–6, so four boundaries relied on deterministic successor selection. Episode rejection was 0/50 per model (Wilson 95% upper bound 7.135%), not evidence of zero population rejection risk. All variants used 52 recovery attempts across 50 episodes. There were zero detected direct writes in 1,451,030 correlated integrity checks. The preselected successful seed 9001/model 2026 sequence is retained in Figure G, with boundary labels rather than fabricated action instants. [N6](#n6).

**Interpretation and limitation.** The learned gate introduced no observed clean success degradation in this sample, but neither incremental benefit nor necessity was demonstrated. Zero discordance does not establish equivalence or noninferiority, and five models do not turn 50 environments into 250 independent physical trials. Symbolic completion and legal authorization do not certify physical handoff; endpoint records alone do not identify the contact-dynamics cause of the three shared failures. [M10](#m10), [N6](#n6).

### 5.8. Targeted contrast closed-loop failure boundary

**Question.** Does the retained offline contrast weakness translate into an authorization and task-completion failure when only the gate input is changed?

**Observed evidence.** For checkpoint 2026 on 30 matched environments, ungated, clean-gate, and factor 0.5 contrast each achieved 29/30 successes (96.667%; Wilson 95% CI 83.330–99.409%). Factor 0.25 contrast achieved 0/30 (0–11.351%). Clean-to-strong transitions were (0, 29, 0, 1), a −96.667-point difference; exact p = 3.7252903×10⁻⁹ and two-test Holm p = 7.4505806×10⁻⁹. Clean-to-moderate had zero discordance and raw/adjusted p = 1. All 120 planned episodes are retained. [N7](#n7).

Strong contrast caused 30/30 episode rejections (Wilson 95% interval 88.649–100%), all before phase 4 handoff execution: predicted phase 2 matched neither eligible phase 4 nor latest completed phase 3. There were no WAIT rejections. Clean/moderate had 0/30 rejection episodes each (upper Wilson bound 11.351%). Strong generated 30 rejected decisions among 120 actual calls, a 25% decision fraction distinct from 100% episode rejection. Later phases were unreached, not silently correct. All common raw-image and execution-prefix isolation checks passed. Figure F shows the exact retained seed 9101 native gate images, the legal-rule mismatch, and the outcome/rejection distinction; Table 5 provides the paired analysis. [N7](#n7).

**Interpretation and limitation.** This is a localized gate-induced completion boundary for one prescribed checkpoint. Thirty gate stops caused 29 additional failures relative to clean because seed 9111 already failed physical handoff certification under clean, moderate, and ungated execution. Absence of later physical failures or recoveries after early rejection is not improved safety or efficiency. Moderate performance does not establish equivalence, and the model's 80.377% offline strong-contrast accuracy cannot be converted into closed-loop reliability. Controller perception was not corrupted, and no five-model closed-loop OOD claim is supported. [M10](#m10), [N5](#n5), [N7](#n7).

### 5.9. Deployment and runtime observations

**Question.** What computational observations are retained, and which timing claims do they support?

**Observed evidence.** Corrected training took 234.77±63.93 s per model (sample SD over five fits) on the recorded H100 MIG configuration. In the clean closed-loop study, each learned model contributed 300 actual prediction calls; the mean of per-model latency means was 5.734±0.584 ms. The 345.993-ms first call remains included. In the one-checkpoint contrast study, clean/moderate/strong mean prediction latencies were 6.756/4.420/4.464 ms, with p50/p95 values 4.761/5.710, 4.257/5.267, and 4.275/5.521 ms. The 347.095-ms clean first call remains included. The supplement to Figure E preserves the clean all-call distributions rather than trimming the extreme observation. [N1](#n1), [N6](#n6), [N7](#n7).

For the legacy exported classifier, median prepared-input OpenVINO inference was 7.354000 ms on CPU, 0.963650 ms on integrated GPU, and 2.078500 ms on NPU; corresponding p95 values were 11.468480, 1.314270, and 2.900525 ms. Each device used 30 warmups followed by 300 timed calls on the same machine. Supplementary Table S6 reports these historical component observations without an accuracy column: sampled prototype accuracy is not corrected holdout evidence. [N8](#n8).

**Interpretation and limitation.** These measurements establish recorded component execution, not end-to-end latency guarantees, robot throughput, or corrected-model Intel deployment. CUDA gate timing includes preprocessing whereas the Intel prepared-input calls do not. Fixed condition order, first-call overhead, and different reached-boundary populations confound timing comparisons; shorter strong-contrast episodes are earlier failures, not faster completed tasks. Precision hints do not certify every operator's effective precision. No independent deployment confidence interval or real-robot performance claim is inferred. [M10](#m10), [N8](#n8).

## 6. Discussion

### 6.1. The value and cost of constrained learned authorization

The clean comparison does not establish a task-success benefit from adding the learned gate. The ungated executor, structural control, and five learned variants all succeeded on the same 47 of 50 environments, with matching action and post-physics state hashes. The gate was therefore neither necessary for the observed successful executions nor a demonstrated remedy for the shared physical failures. This negative attribution is central to the paper: a successful hybrid system is not, by itself, evidence that its learned component improved the outcome. Identical observations do not establish statistical equivalence or noninferiority. [N6](#n6), [M10](#m10).

Constrained authorization is useful here as an inspectable interface for studying how a learned prediction affects execution. Its output authority is explicit: the classifier supplies a phase estimate, the deterministic rule accepts or rejects it, and the registered executor supplies the motion. This separation exposes when the graph, rather than exact next-phase recognition, carries the sequence forward. In the clean study, four of six preparation boundaries relied on completed-progress acceptance, not prediction of the eligible phase. The resulting trace identifies the source of each authorization without attributing the executor's geometric or motor competence to the network. This is architectural and analytical utility, not evidence of improved operational reliability. [M1](#m1)–[M3](#m3), [N6](#n6).

The contrast intervention demonstrates the cost of this additional decision dependency. A classifier whose authority is restricted to stopping or permitting a registered skill can still prevent an otherwise executable task from completing. Constraints restrict the actions that can be authorized; they do not guarantee that a valid action will be authorized when needed. The present evidence consequently does not justify recommending the learned gate over the ungated controller for the canonical clean task. It instead makes the trade-off observable: restricted decision authority permits component-specific diagnosis while retaining a possible perception-induced completion failure. [N7](#n7), [M10](#m10).

### 6.2. Physical verification and recovery address different failure modes

The clean failures show why learned authorization and symbolic completion cannot replace physical evaluation. All symbolic steps and final placement checks completed in three environments, yet the required handoff certificate was absent. The evaluated task includes a history of physical transfer, not merely a terminal spoon location. Independent contact-based scoring is therefore necessary to substantiate this paper's physical-success endpoint; it is not an online corrective signal and does not itself improve execution. The retained endpoint records establish the missing certificate but do not identify the detailed contact mechanism of those later failures. [M3](#m3), [M5](#m5), [N6](#n6).

Recovery addresses a different problem: an implemented online check detects a recoverable placement error, after which the deterministic supervisor may select a registered correction. The historical matched comparison—15/100 successes without recovery or with blind retry versus 96/100 with adaptive recovery—supports the practical value of those corrections within that task and revision. It does not show that every successful episode requires recovery, that recovery is learned, or that the candidate-ranking heuristic is optimal. Nor does it establish an interaction benefit between learned authorization and recovery, because that historical comparison is not a factorial evaluation of gate and recovery choices. The separate severity study further limits the result: success falls as the joint perturbation envelope expands, and a visibility-only privileged substitution does not restore the missing successes. [M4](#m4), [N2](#n2), [N3](#n3).

The readiness and dwell studies also distinguish detecting a problem from correcting it. A frozen proprioceptive threshold retained conditional predictive discrimination, but gated dwell did not meet its primary confirmatory efficacy criterion and lost two certifications that baseline retained. Fewer inserted holds do not establish equivalent efficacy or faster completed tasks. Taken together, these observations support keeping phase authorization, online endpoint checks, corrective action, and independent outcome scoring as separate functions. None can be treated as a validated substitute for the others on the basis of classifier accuracy or a plausible intervention alone. [N4](#n4), [M10](#m10).

### 6.3. Why offline classification does not determine closed-loop reliability

Offline accuracy, authorization acceptance, and physical completion measure different objects. The offline target is a recorded controller phase or an incompatible-command label; it is not an annotation of grasp security, task feasibility, or completed physical transfer. Its record-weighted average also aggregates dependent images and commands from source trajectories. Closed-loop operation instead queries selected preparation boundaries and interprets predictions through the fixed rule. Because that rule accepts both the eligible phase and the latest completed phase, an accepted prediction need not be an exact next-skill classification. Conversely, a phase error at one decisive boundary can terminate the entire episode. [M2](#m2), [M6](#m6), [N1](#n1), [N6](#n6), [N7](#n7).

This distinction explains why the reported metrics cannot be converted into one another. Five models achieved high fresh record accuracy on the same 24 successfully collected trajectories, yet no model classified every record of any trajectory perfectly. The later closed-loop studies used different environment blocks, raw-RGB boundary observations rather than stored JPEG records, and an episode-level physical endpoint. They are linked evaluations of frozen models, not repeated measurements of an identical population. Multiplying a record accuracy across six boundaries would additionally impose an unsupported independence assumption and ignore the authorization rule and physical controller. No such reliability estimate is warranted. [N1](#n1), [N5](#n5)–[N7](#n7), [M10](#m10).

The bounded modality interventions provide evidence of input sensitivity, not broad reasoning ability. In particular, the image-swap diagnostic retains the original target label while changing the image to another phase. Its low original-label agreement shows that the prediction responds to the changed image; it is not classification accuracy against the replacement image's phase and is not itself a physical robustness result. The separate same-image instruction intervention tests a recorded phase target versus WAIT under matching and incompatible commands. Neither diagnostic establishes general language understanding or reliable motor execution. [N1](#n1), [N10](#n10).

### 6.4. Strong contrast exposes a lagging phase estimate at a critical boundary

The targeted experiment localizes an execution failure to the learned authorization path. With only checkpoint 2026's gate input changed, strong contrast produced 30 stops at the handoff preparation boundary. At that point, prediction 2 matched neither eligible phase 4 nor latest completed phase 3. The saved strong-condition sequence was 1, 1, 2, 2 at eligible phases 1, 2, 3, 4. Thus, the estimate lagged completed progress; it did not decrease from its preceding prediction. Describing this as a “phase regression” is defensible only relative to the executor's completed phase, not as temporal regression of classifier outputs or backward physical robot motion. The more precise description is a lagging phase estimate that violates the fixed authorization rule. [N7](#n7), [N10](#n10).

Matched initializations, raw images, and common execution prefixes support attribution to the gate-only contrast intervention within this protocol. The resulting endpoint change was 29/30 clean successes to 0/30 under strong contrast: 30 rejections, but only 29 additional failures because one environment already lacked physical handoff certification under clean execution. The preserved controller perception and the shared prefixes make this more specific than a general statement that visual degradation harms manipulation. The failure occurred in the interface between phase estimation and legal authorization, before the remaining physical sequence could be evaluated. [N7](#n7).

Stopping on an unacceptable prediction is the implemented response, not proof that the system detected a physical hazard or entered a verified safe state. Strong contrast did not produce WAIT predictions, and the experiment does not establish calibrated uncertainty or an OOD detector. Likewise, the absence of later physical failures in stopped episodes is a consequence of truncation, not improved manipulation reliability. The study identifies the decisive prediction–rule mismatch but does not establish which visual features caused the classifier to retain phase 2, nor whether a different temporal model or rejection policy would repair the outcome. Those are untested explanations or alternatives, not results of the frozen study. [M2](#m2), [N5](#n5), [N7](#n7), [M10](#m10).

### 6.5. Positioning the hybrid architecture

MISE's distinction from the action-generating policies reviewed in Section 2 is one of control authority, not an assertion that end-to-end policies lack constraints, feedback, or verification. The learned component here predicts a restricted controller phase. A bounded rule-based parser constructs the DAG; the registered deterministic executor supplies camera-parameterized motions; separate checks, bounded corrections, and privileged scoring retain their own roles. This allocation makes component-level interventions and failure attribution possible without claiming that the entire system is learned. It also confines the system to the engineered task, observations, and skill registry. [M1](#m1)–[M5](#m5).

The retained ACT development failures do not establish the superiority of this allocation over learned motor control. Both full-task candidates failed the same single smoke environment, and their saved records do not bind the evaluated checkpoint bytes sufficiently for a rigorous comparative benchmark. The separate mug-only learned-policy result also precludes treating those failures as evidence that learned control is generally ineffective. The strongest defensible contribution is therefore an audited systems analysis: it separates what the learned gate recognizes, what the deterministic rule authorizes, and what the physical evaluator certifies, while retaining cases where these outcomes disagree. The evidence supports that bounded distinction, not a new general-purpose VLA, a formal assurance method, or a cross-policy performance ranking. [N9](#n9), [M10](#m10).

## 7. Limitations

### 7.1. Task, scene, and simulation scope

The main evaluation concerns one registered bimanual table-setting task with two fixed-base simulated SO-101 arms. Scene geometry, primitive objects, colored fiducials, camera calibration, goal regions, and the available skill signatures are narrow and task-specific. Fresh nominal trajectories and prescribed perturbations do not establish transfer to new tasks, object families, embodiments, arbitrary language, or uncontrolled scenes. All manipulation results are simulation-only: no real-robot experiment or simulator-to-hardware validation supports the reported rates. Historical execution on Intel compute devices is not evidence of physical robot deployment. [M1](#m1), [N1](#n1), [N3](#n3), [N8](#n8).

### 7.2. Learned authority and engineered execution

Low-level motor execution is deterministic, not learned. The task-specific VLA gate is a seven-class image/text classifier trained on controller-phase labels; it is not a general-purpose VLM, learned DAG generator, or learned action policy. Its fixed-vocabulary, mean-pooled text representation and boundary-only image observations limit the interpretation of the language and visual diagnostics. Language diversity is limited to the canonical command and fixed instruction/paraphrase templates used in the respective protocols. The specialized executor order is not arbitrary DAG scheduling, and recovery consists of predefined motions selected under declared metadata and finite budgets. There is no learned recovery policy, general replanning capability, or demonstrated advantage from persistent recovery memory in the reported gate studies. [M1](#m1)–[M4](#m4), [N5](#n5).

### 7.3. Data selection and statistical dependence

The original test has four represented trajectories and was previously inspected. Correcting train-objective class counts does not make that test pristine or rehabilitate the contaminated prototype. Fresh VLA data are success-conditioned: 25 collection attempts yielded 24 represented trajectories, while failed source 8024 contributed no classifier examples. Original failed source 62001 was likewise absent from the fixed test records. The fresh holdout remains within the same nominal task distribution; it is not a test of new tasks, object families, or unrestricted instructions. Multiple images within a trajectory, three commands per image, repeated conditions, and five models on shared data are dependent observations. Model-seed SD describes fitting variability, not uncertainty over an unrestricted trajectory population. Exact identity isolation does not exclude near-duplicate visual structure, and absent clean per-record predictions limit individual clean-to-corrupted error attribution. [N1](#n1), [N5](#n5), [M10](#m10).

The physical studies also reuse matched environments across variants; 350 clean episodes do not constitute 350 independent environment draws. Wilson intervals describe marginal rates, not paired effects, and zero discordance does not establish equivalence or noninferiority. Selected fork/handoff diagnostic cases cannot estimate population mechanism frequencies. Earlier recovery comparisons are exploratory and revision-specific, and some numerical seed IDs were reused in different historical protocols. Their results cannot be pooled into a larger independent confirmation. [N2](#n2)–[N4](#n4), [N6](#n6), [M10](#m10).

### 7.4. Missing comparative benefit and restricted OOD coverage

No clean task-success improvement from the learned gate was demonstrated. The five learned variants matched the ungated and structural controls on the same 47/50 successful environments, without a rejection or observed physical repair attributable to the gate. The failed ACT closed-loop comparator consists only of two development candidates tested on the same smoke environment, not an adequately evaluated competitive baseline. Consequently, the study cannot rank hybrid deterministic execution against modern learned motor policies or isolate a general sample-efficiency advantage. [N6](#n6), [N9](#n9), [M10](#m10).

The Phase-5 closed-loop contrast result uses one frozen VLA checkpoint, training seed 2026, on 30 matched environments. Its selection and conditions were fixed for that study, but the offline scan motivated contrast as a targeted weakness. Five-model offline OOD evaluation must not be presented as five-model closed-loop OOD validation. Only the gate input was corrupted; controller perception was preserved. The prescribed image transforms and paraphrase sets do not cover arbitrary visual shifts, simultaneous controller/gate corruption, or open-ended instructions. [N5](#n5), [N7](#n7).

### 7.5. Verification, recovery, and assurance limits

Online pick/handoff records acknowledge commanded transitions rather than certifying physical transfer. The independent evaluator uses scene-specific privileged predicates in the same simulator process; it is logically separate from control but not a security sandbox, external ground-truth instrument, or hardware safety certificate. Its contact and stability thresholds define the evaluated task rather than proving universal physical validity. The direct-write audit covers specified free-joint values around controller advancement, not every simulator mutation. A gate rejection terminates further authorization without proving a safe stop. [M3](#m3), [M5](#m5), [N6](#n6), [N7](#n7).

Recovery is bounded by the registered candidate set and engineering assumptions, and success falls substantially under expanded physical perturbations. The readiness diagnostic does not guarantee a secure grasp or a useful intervention. Gated dwell failed its primary confirmatory efficacy criterion despite a positive point estimate, and older selected handoff traces cannot identify the contact-dynamics cause of later endpoint-only failures. These negative results remain limitations of the proposed framework, not evidence that all possible recovery interventions are ineffective. [N3](#n3), [N4](#n4), [N6](#n6), [M10](#m10).

### 7.6. Provenance and deployment boundaries

Archival provides committed numerical evidence, but it does not establish retrospective preregistration, complete historical evaluated-weight binding, or availability of every large raw trajectory. In particular, the ACT smoke outcomes cannot be assigned to an exact saved checkpoint solely from the later training minima. Timing evidence is also limited: CUDA calls include preprocessing and first-call overhead, whereas the historical Intel measurements use prepared inputs and a different legacy classifier. Repeated calls on one machine, fixed condition order, and differing reached-boundary populations do not establish independent deployment uncertainty, end-to-end latency guarantees, or task throughput. [N8](#n8), [N9](#n9), [M10](#m10).

## 8. Conclusion

MISE provides a simulation study of task-specific learned progress authorization coupled to a validated DAG, deterministic camera-guided bimanual manipulation, online checks, bounded recovery, and independent physical evaluation. The frozen evidence distinguishes classifier performance from permission to execute and from successful physical completion. All five learned gates matched both controls at 47/50 successes on the same clean environments, demonstrating observed compatibility but no incremental task-success benefit. In a separate gate-only contrast study using one frozen checkpoint on 30 matched environments, strong contrast produced a lagging phase estimate at handoff preparation and reduced success from 29/30 under clean input to 0/30. The constraint rule stopped execution; it did not establish hazard detection or safe recovery. [N6](#n6), [N7](#n7), [N10](#n10).

Independent physical scoring exposed handoff deficits despite symbolic completion, while historical recovery comparisons supported a bounded benefit from predefined corrections. The unsuccessful dwell confirmation and inadequate ACT comparison limit stronger interpretations. The paper's contribution is an inspectable, evidence-traced account of these component roles and failure boundaries, not end-to-end learned manipulation, broad real-world generalization, or superiority over learned motor policies. Within the tested task, high offline classification accuracy is insufficient evidence of reliable closed-loop physical completion. [N1](#n1)–[N4](#n4), [N6](#n6), [N9](#n9), [M10](#m10).

## Declarations

### Funding

[AUTHOR INPUT REQUIRED — State all funding sources and grant identifiers, or explicitly confirm that no external funding supported this work.]

### Acknowledgments

[AUTHOR INPUT REQUIRED — Identify acknowledged assistance and obtain any necessary consent, or confirm that no acknowledgments are required.]

### Conflict of interest

[AUTHOR INPUT REQUIRED — Supply the authors' competing-interest declaration; no absence of conflicts is assumed.]

### Data availability

The numerical research evidence and saved publication-source frames are committed in a private research repository. Archival does not include every large raw source trajectory or historical evaluated checkpoint, as detailed in Section 7.6. [M10](#m10), [N9](#n9).

[AUTHOR INPUT REQUIRED — Provide the approved public archive or access procedure, persistent identifier if assigned, license, and any restrictions. No public release, DOI, or unrestricted availability is asserted.]

### Code availability

The implementation, frozen protocols, and publication extraction scripts are retained in the private research repository.

[AUTHOR INPUT REQUIRED — Confirm the release URL or access procedure, release revision, license, dependency instructions, and timing. No future public release is promised.]

### Ethics statement

The reported manipulation evaluation is simulation-only; historical compute-device measurements are not physical-robot experiments. [M10](#m10).

[AUTHOR INPUT REQUIRED — Confirm the applicable institutional and journal requirements and whether an ethics statement, approval, or exemption is required. Supply only verified details; no approval or exemption is inferred.]

### Author contributions

[AUTHOR INPUT REQUIRED — Assign contribution roles to the confirmed authors and obtain their approval of attribution, authorship order, and the manuscript. Do not infer roles from repository access or commit history.]

## References

Author lists longer than three names are abbreviated here except where a short complete list clarifies attribution. Conference year and proceedings-publication year are distinguished when they differ. Preprints are explicitly versioned. The RT-2 and SayCan author labels follow the published PDF bylines, not the conflicting PMLR website export order. Display-label suffixes distinguish Huang et al., 2023a (R08) from 2023b (R10), and Liu et al., 2023a (R18) from 2023b (R13). Bibliographic verification and remaining qualifications are recorded in [the reference audit](reference-audit-v0.4.md).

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
**R22.** Intel/OpenVINO. “Benchmark Tool.” Versioned 2024 technical documentation, accessed 2026-09-30. [Official documentation](https://docs.openvino.ai/2024/learn-openvino/openvino-samples/benchmark-tool.html). Vendor documentation, not a robotics research paper or evidence of MISE's exact installed runtime version.

<a id="r23"></a>
**R23.** Kaiming He, Xiangyu Zhang, Shaoqing Ren, and Jian Sun. “Deep Residual Learning for Image Recognition.” *IEEE Conference on Computer Vision and Pattern Recognition*, pp. 770–778, 2016. [Official open-access proceedings](https://openaccess.thecvf.com/content_cvpr_2016/html/He_Deep_Residual_Learning_CVPR_2016_paper.html).

<a id="r24"></a>
**R24.** Emanuel Todorov, Tom Erez, and Yuval Tassa. “MuJoCo: A physics engine for model-based control.” *IEEE/RSJ International Conference on Intelligent Robots and Systems*, pp. 5026–5033, 2012. [DOI: 10.1109/IROS.2012.6386109](https://doi.org/10.1109/IROS.2012.6386109). Cited for simulator identification only, not a fidelity guarantee.

## Final figure placements and captions

Stable figure identifiers preserve correspondence with the frozen evidence package; publisher numbering remains deferred. Placements below identify the intended manuscript location. SVG/PNG artwork exists for A–G; manual Figures 1–2 remain explicit author-review placeholders. Use each plate at its declared width, without shrinking a double-column plate to single-column size. Captions are finalized independently of the later PDF conversion.

### Figure 1 — Architecture (main paper)

[MANUAL FIGURE PLACEHOLDER — Figure 1: editable draw.io recreation and final-size review required; no finished artwork is claimed.]

Placement: after Section 3.1. Provisional 180 × 130 mm, with the specification allowing 145-mm height if necessary. [Frozen recreation specification](drawio-specifications-v0.2.md#figure-1--full-mise-system-architecture).

**Figure 1. Information and authority boundaries in MISE.** The learned RGB/text classifier supplies a task-specific phase prediction to deterministic authorization. A bounded parser constructs the validated graph, and registered camera-guided skills produce motor commands. Online image checks and finite corrections remain separate from independent privileged physical scoring. Pick/handoff command records do not certify physical transfer, and the evaluator does not provide policy feedback. Independence is logical rather than a process-level security sandbox; neither graph validation nor fail-closed termination establishes formal safety.

### Figure 2 — DAG and registered schedule (main paper)

[MANUAL FIGURE PLACEHOLDER — Figure 2: editable draw.io recreation and final-size review required; no finished artwork is claimed.]

Placement: after Section 3.2. Provisional 180 × 120 mm. [Frozen recreation specification](drawio-specifications-v0.2.md#figure-2--validated-task-dag-and-execution-structure).

**Figure 2. Task prerequisites, registered execution, and learned authorization are different structures.** (a) The goal-only table-setting DAG contains seven nodes and four prerequisite edges; plate and mug nodes are independent. (b) The specialized controller executes drawer/mug in its registered parallel group followed by phases 2–6, with B parking during fork execution. Column widths are schematic, not measured durations. (c) The fixed gate accepts an eligible-phase or completed-progress prediction; the latter does not mean exact next-skill classification. The diagram does not claim general online DAG scheduling or collision-free arbitrary parallelism.

### Main-paper evidence figures

#### Figure A — Recovery and physical perturbations

Placement: after Sections 5.1–5.2; main paper, 180 × 85 mm. [SVG](figures/v0.4/figure-a-recovery.svg) · [PNG preview](figures/v0.4/figure-a-recovery.png) · [Provenance](figures/v0.4/figure-a-recovery.provenance.json).

Figure A. Recovery and shifted-scene success. (a) Marginal full-task success with saved 95% Wilson intervals on 100 matched nominal seeds (2001–2100); paired gains/losses and tests are in Table 2. (b) Each severity uses the same 100 seeds (3001–3100), a different block from (a). Filled circles show normal RGB execution and open squares the privileged-fallback diagnostic; their rates coincide. The diagnostic is not a deployable perception result. Severity levels are discrete scene-randomization regimes, not an interpolated physical scale. Both success axes start at zero; intervals describe environment episodes, not control steps.

#### Figure C — Fixed and fresh classifier populations

Placement: after Section 5.5; main paper, 180 × 125 mm. [SVG](figures/v0.4/figure-c-vla-generalization.svg) · [PNG preview](figures/v0.4/figure-c-vla-generalization.png) · [Provenance](figures/v0.4/figure-c-vla-generalization.provenance.json).

Figure C. Frozen five-seed classifier generalization. (a) Each heatmap cell is frame-command accuracy for one trained model on one of 24 represented fresh source trajectories; the restricted color scale is explicitly 96.8–98.0%. (b) Linked points compare the same models on the previously inspected fixed test (4 trajectories, 555 images, 1665 frame-command examples) and fresh holdout (24 trajectories, 3360 images, 10080 examples). Horizontal offsets separate overlapping models only; accuracy remains on a restricted 96–100.25% axis. (c) The empirical CDF uses 24 trajectory means, each averaged over five models, not 120 independent trajectories. Planned source 8024 failed independent task verification and contributed no classifier examples; no failed-source performance is inferred. Model variability and trajectory variability are distinct; exact model summaries are in Table 4. Five training seeds share their evaluation examples. Three commands per image and frames within a trajectory are dependent; model sample SD is descriptive, not a confidence interval. No frame/model pooling is used for inferential uncertainty.

#### Figure E — Matched clean outcomes and authorization

Placement: after Section 5.7; main paper, 90 × 130 mm. [SVG](figures/v0.4/figure-e-clean-closed-loop.svg) · [PNG preview](figures/v0.4/figure-e-clean-closed-loop.png) · [Provenance](figures/v0.4/figure-e-clean-closed-loop.provenance.json).

Figure E. Clean closed-loop comparison on 50 matched environment seeds (9001–9050). (a) The displayed 2×2 table is common to each of the ten learned-model versus control comparisons: 47 joint successes, 3 joint physical failures, and no discordance. Controls are ungated and the structural expected-phase gate (artifact label oracle, not a privileged-perception or physical oracle); five learned checkpoints share this same environment block. The 50 environments are not 250 or 350 independent trials, and zero discordance does not establish equivalence. (b) Every learned model followed the same six-boundary authorization pattern: E accepts the eligible phase and C accepts the latest completed phase; each model recorded 100 E and 200 C decisions with no gate rejection. Detailed paired tests are in Table 5; full seed-level and latency detail are supplementary. Low-level control and independent task verification remained unchanged.

#### Figure F — Exact contrast inputs and gate decisions

Placement: after Section 5.8; main paper, 180 × 117 mm. [SVG](figures/v0.4/figure-f-contrast-boundary.svg) · [PNG preview](figures/v0.4/figure-f-contrast-boundary.png) · [Provenance](figures/v0.4/figure-f-contrast-boundary.provenance.json).

Figure F. Saved native 256×256 gate inputs at the common pre-handoff phase-4 boundary of preregistered seed 9101, model 2026, from the 30-environment contrast study. No image is cropped or enhanced. The clean and moderate (factor 0.5) inputs predict phase 3 and are accepted as latest-completed progress; the strong (0.25) input predicts 2, outside legal set {3,4}, and fails closed. The raw RGB source is identical across these matched boundaries; corruption affects only the learned gate input, not the controller camera. This particular clean/moderate episode succeeds and its strong counterpart is rejected. The strong prediction sequence 1,1,2,2 is a stale/lagging estimate, not a temporal decrease. Across the full population, clean and moderate succeed in 29/30 and strong in 0/30: 30 gate stops correspond to 29 additional failures because one clean episode already failed physically. Paired tests are in Table 5; this one preregistered qualitative example is not the population denominator.

#### Figure G — Complete video-independent task sequence

Placement: after Section 3.2, with a cross-reference from Section 5.7; main paper, 180 × 165 mm. [SVG](figures/v0.4/figure-g-task-montage.svg) · [PNG preview](figures/v0.4/figure-g-task-montage.png) · [Provenance](figures/v0.4/figure-g-task-montage.provenance.json).

Figure G. Complete eight-boundary stream from preregistered seed 9001/model 2026, in recorded order, so the task progression can be inspected without opening the video. Stage and phase labels are outside the unchanged saved images. Panels b–g precede the labeled phase; they do not show that phase completed. Initial a and phase-1 b have identical pixels, qpos and time (0.6 s); the dashed connection means authorization only, not motion. Solid arrows, including d-to-e row wrap, indicate recorded executor progression. Between b and c, drawer opening and concurrent mug placement (steps 1 and 7) complete; subsequent intervals execute plate placement (2), spoon retrieval (3), handoff (4), spoon placement with bounded recovery (5), and fork placement plus arm-B parking (6). These are observed transitions, not new DAG edges or learned low-level actions. Predicted/eligible phase labels show constrained authorization, while deterministic skills execute motions and the final evaluator independently establishes success. Images are existing 768×768 offline visualizations from the original captured states, not the separate 256×256 gate inputs; this generator performs no simulation or new rendering. Eight frames contain seven distinct images. Fixed framing partially clips arm B and cannot verify contact retention; no unsaved moving-handoff state is invented. One preselected successful episode is qualitative evidence, not a success-rate sample.

### Supplementary evidence figures

#### Supplementary Figure A-S1 — Registry and failure detail

Placement: supports Sections 5.1–5.2; supplement, 180 × 135 mm. [SVG](figures/v0.4/figure-a-s1-recovery-detail.svg) · [PNG preview](figures/v0.4/figure-a-s1-recovery-detail.png) · [Provenance](figures/v0.4/figure-a-s1-recovery-detail.provenance.json).

Supplementary Figure A-S1. (a) Saved marginal success and 95% Wilson intervals for direct-only, cautious-only, and adaptive recovery on the same 100 nominal seeds. (b) Every failed normal-RGB episode is assigned once to the frozen exclusive taxonomy at each severity; a combined fork-placement/handoff category is retained, not split or double-counted. Rows each contain 100 trials including successes omitted from this failure-only display; unknown failures are zero. These mechanisms and regime-specific outcomes are descriptive, not component-level causal effects.

#### Supplementary Figure B1 — Handoff mechanism and readiness

Placement: supports Section 5.3; supplement, 180 × 105 mm. [SVG](figures/v0.4/figure-b1-handoff-readiness.svg) · [PNG preview](figures/v0.4/figure-b1-handoff-readiness.png) · [Provenance](figures/v0.4/figure-b1-handoff-readiness.provenance.json).

Supplementary Figure B1. (a) Frozen failure taxonomy for 50 selected seed–severity cases from 28 unique seeds; this selected subset is not a failure-rate denominator. (b) Final-10-sample actual B-gripper population SD (ddof=0) for handoff-reaching development (94/100) and fresh confirmation (93/100) episodes, separated by simulator certification. The frozen readiness threshold is 0.003489705660270892 rad (secure at or below threshold). Horizontal jitter separates points only and has no statistical meaning. Logarithmic vertical spacing is explicit; telemetry readiness is not image-only contact verification.

#### Supplementary Figure B2 — Readiness and dwell confirmation

Placement: supports Section 5.3; supplement, 180 × 145 mm. [SVG](figures/v0.4/figure-b2-dwell-confirmation.svg) · [PNG preview](figures/v0.4/figure-b2-dwell-confirmation.png) · [Provenance](figures/v0.4/figure-b2-dwell-confirmation.provenance.json).

Supplementary Figure B2. (a,b) Frozen readiness confirmation retains 93 handoff-reaching episodes: rows are true simulator certification and columns predicted readiness; saved Wilson intervals are marginal sensitivity/specificity intervals. (c,d) The separate one-second dwell study includes 20 reached development cases and 93 reached confirmation cases (out of 100 confirmation trials). Lines summarize each study rather than pairing the different study populations. Gated dwell rescued 7 and lost 2 confirmation handoffs; exact two-sided McNemar p=0.1796875. The preregistered confirmatory criterion was not met, so this is not evidence that readiness gating improved handoff success. Detailed endpoints and tests are retained in the frozen research notes experiment-8c-dwell-development.md and experiment-8c-dwell-confirmation.md.

#### Supplementary Figure C-S1 — Metric and modality detail

Placement: supports Sections 5.4–5.5; supplement, 180 × 155 mm. [SVG](figures/v0.4/figure-c-s1-modality-detail.svg) · [PNG preview](figures/v0.4/figure-c-s1-modality-detail.png) · [Provenance](figures/v0.4/figure-c-s1-modality-detail.provenance.json).

Supplementary Figure C-S1. (a,b) Five linked training-seed values on the inspected fixed and fresh populations (restricted macro-metric vertical axes). (c) Fresh full-task-command image-swap diagnostic: scoring retains the original example label after replacement by a different-phase image, so the reduced score is original-label agreement, not accuracy against the replacement image's phase. (d) Matching commands target the source phase, incompatible blocked commands target WAIT, and paired-switch success requires both outputs correct for the same image. These checks are bounded to the recorded templated command/image populations. Model points are horizontally separated for visibility only. These diagnostics do not establish general language grounding, out-of-template planning, or open-ended causal understanding. Five training seeds share their evaluation examples. Three commands per image and frames within a trajectory are dependent; model sample SD is descriptive, not a confidence interval. No frame/model pooling is used for inferential uncertainty.

#### Supplementary Figure D1 — Offline visual severity

Placement: supports Section 5.6; supplement, 180 × 170 mm. [SVG](figures/v0.4/figure-d1-visual-severity.svg) · [PNG preview](figures/v0.4/figure-d1-visual-severity.png) · [Provenance](figures/v0.4/figure-d1-visual-severity.provenance.json).

Supplementary Figure D1. Offline visual corruption accuracy for five frozen training seeds, their mean (black), and reused clean mean (dashed). Each native transform's actual settings are shown in increasing-severity order; decreasing factors/quality therefore run right-to-left numerically where appropriate. Brightness and contrast are factors, Gaussian blur is a pixel radius, noise is 8-bit intensity SD, JPEG is quality, and occlusion is a single gray square's nominal area fraction. Transformations precede 128×128 classifier resize. The common accuracy axis is restricted to 38–101%; lines connect only three preregistered levels, not a fitted response. These are offline classifications, not closed-loop success or evidence of general corruption robustness. Five training seeds share their evaluation examples. Three commands per image and frames within a trajectory are dependent; model sample SD is descriptive, not a confidence interval. No frame/model pooling is used for inferential uncertainty.

#### Supplementary Figure D2 — Language and combined shifts

Placement: supports Section 5.6; supplement, 180 × 110 mm. [SVG](figures/v0.4/figure-d2-language-combined.svg) · [PNG preview](figures/v0.4/figure-d2-language-combined.png) · [Provenance](figures/v0.4/figure-d2-language-combined.provenance.json).

Supplementary Figure D2. (a) Five training-seed accuracies and their mean for the reused clean condition and three fixed paraphrase sets; these sets are categorical, not a continuous language-severity scale. (b) Matched clean-minus-condition accuracy losses: brightness only, the same brightness with language set 2, and language set 2 alone. Fine lines retain per-model variability. Positive values mean worse than clean. Matching does not establish additive or interacting causal mechanisms. All conditions reuse the same 24 represented trajectories; no unseen task or free-form-language success is claimed. Five training seeds share their evaluation examples. Three commands per image and frames within a trajectory are dependent; model sample SD is descriptive, not a confidence interval. No frame/model pooling is used for inferential uncertainty.

#### Supplementary Figure D3 — Class-wise signed losses

Placement: supports Section 5.6; supplement, 180 × 170 mm. [SVG](figures/v0.4/figure-d3-class-loss.svg) · [PNG preview](figures/v0.4/figure-d3-class-loss.png) · [Provenance](figures/v0.4/figure-d3-class-loss.provenance.json).

Supplementary Figure D3. Class-by-corruption mean recall loss across five models; all 24 non-clean conditions are retained in two readable blocks. Positive orange values indicate lost recall and negative blue values improved recall. The explicitly asymmetric scale is −5 to +90 percentage points with neutral zero; neither end clips a plotted value. Class supports per model are 3360, 1008, 912, 1344, 768, 1296, and 1392 frame-command examples for classes 0–6, respectively. These repeated examples are not independent statistical replicates. Bright. abbreviates brightness and Occl. occlusion; combined means brightness plus language set 2. Clean per-record predictions are unavailable, so error-transition or example-level paired tests are not inferred.

#### Supplementary Figure D4 — Trajectory-wise signed losses

Placement: supports Section 5.6; supplement, 180 × 155 mm. [SVG](figures/v0.4/figure-d4-trajectory-loss.svg) · [PNG preview](figures/v0.4/figure-d4-trajectory-loss.png) · [Provenance](figures/v0.4/figure-d4-trajectory-loss.provenance.json).

Supplementary Figure D4. Five-model mean clean-minus-condition accuracy for every represented fresh trajectory under every non-clean offline condition. Source 8024 is not a missing heatmap measurement: it failed full-task verification and yielded no classifier examples. The signed color range is explicitly asymmetric (−1 to +40 percentage points), neutral at zero, and contains all values without clipping. Columns are 24 environment trajectories, rows reuse those trajectories, and five models are averaged within each cell; these 576 cells are not independent replicates. Corruption-family abbreviations match Supplementary Figure D3.

#### Supplementary Figure E-S1 — Complete matched outcome matrix

Placement: supports Section 5.7; supplement, 180 × 150 mm. [SVG](figures/v0.4/figure-e-s1-seed-outcomes.svg) · [PNG preview](figures/v0.4/figure-e-s1-seed-outcomes.png) · [Provenance](figures/v0.4/figure-e-s1-seed-outcomes.provenance.json).

Supplementary Figure E-S1. Complete matched clean-study outcome matrix, split into two 25-seed blocks solely for readability. Columns retain ungated, the structural expected-phase gate (artifact label oracle, not a perception or physical oracle), and all five checkpoint seeds. Physical failures at 9004, 9007, and 9043 occur in every column; all other 47 environments succeed in every column. Color and × symbols redundantly encode failure. Every episode is retained; shared rows cannot be pooled across checkpoints as independent environments.

#### Supplementary Figure E-S2 — Complete prediction-call timing

Placement: supports Section 5.9; supplement, 90 × 110 mm. [SVG](figures/v0.4/figure-e-s2-gate-latency.svg) · [PNG preview](figures/v0.4/figure-e-s2-gate-latency.png) · [Provenance](figures/v0.4/figure-e-s2-gate-latency.provenance.json).

Supplementary Figure E-S2. Empirical CDF of all 300 synchronized prediction calls per clean-study model, including preprocessing and initial calls, but excluding rendering and model loading. The logarithmic horizontal scale retains the slow first call (about 346 ms) rather than clipping or warming it away. Five curves describe separately run checkpoints in fixed run order, not randomized hardware comparisons. The 1500 calls share 50 environment seeds and are not independent episode replications. Latency is secondary implementation evidence, not success or safety evidence.

The [figure manifest](figures/v0.4/figure-manifest.json) and [layout audit](figure-layout-audit-v0.4.json) record frozen inputs, display transformations, captions, output hashes, and measured text sizes. No new experiment, model inference, image enhancement, or PDF export is part of this package.

## Main-paper tables and supplementary table links

Stable table identifiers preserve the evidence mapping across manuscript versions. Tables 2, 4, and 5 are main-paper assets; expanded Tables S1–S6 are supplementary. The component summary in Section 3.1 remains part of the Method. These are separate views of existing evidence, not additional samples.

### Table 2. Paired recovery effects

Matched full-task recovery evidence on 100 environment seeds (2001–2100), comparing each reference condition with the adaptive registry. Gains/losses count adaptive-only/reference-only successes; Δ is adaptive minus reference in percentage points. Exact two-sided McNemar p values are historical exploratory tests, without a prospectively frozen multiplicity family.

| Reference → adaptive | Successes / 100 | Gains / losses | Δ (pp) | Exact p |
| --- | --- | --- | --- | --- |
| No recovery | 15 → 96 | 81 / 0 | +81 | 8.27181e-25 |
| Blind retry | 15 → 96 | 81 / 0 | +81 | 8.27181e-25 |
| Direct-only registry | 86 → 96 | 10 / 0 | +10 | 0.00195312 |
| Cautious-only registry | 93 → 96 | 3 / 0 | +3 | 0.25 |

Adaptive succeeds on 96/100 (Wilson 95% CI 90.163–98.434%); no recovery and blind retry each succeed on 15/100 (9.306–23.284%). Full marginal intervals, all four-cell paired counts, attempts, and the additional exploratory direct→cautious comparison are retained in [Supplementary Table S2](tables/v0.4/table-s2-recovery.md). Registry restrictions also remove the default fork correction, so they do not isolate ranking alone. A nonsignificant cautious-versus-adaptive comparison is not equivalence.

Full precision and source selectors: [table-2-recovery-main.json](tables/v0.4/table-2-recovery-main.json) and [provenance](tables/v0.4/table-2-recovery-main.provenance.json). Descriptive republication of frozen records; no new experiments.

### Table 4. Classifier populations and model variation

Corrected task-specific progress classification in two test populations. Metrics are percentages reported as mean ± sample SD across five frozen training seeds (42, 123, 2026, 3407, 7777); SD is in percentage points, not a confidence interval. The same models share each population, and each image contributes three dependent command examples. These are classifier scores, not physical task success.

| Population | Represented / attempted trajectories | Images | Frame–command records |
| --- | --- | --- | --- |
| Inspected fixed | 4 / 5 | 555 | 1,665 |
| Fresh nominal | 24 / 25 | 3,360 | 10,080 |

| Population | Accuracy (%) | Macro recall (%) | Macro F1 (%) |
| --- | --- | --- | --- |
| Inspected fixed | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 |
| Fresh nominal | 97.333 ± 0.013 | 96.333 ± 0.012 | 96.926 ± 0.012 |

The fixed test was already inspected and represents only four trajectories; failed source 62001 is absent. Fresh collection remains success-conditioned within the same bounded task distribution: failed source 8024 contributes no classifier records. Across fresh sources, each model has 0/24 all-example-perfect trajectories (Wilson 95% CI 0–13.798%), not 0/24 successful robot tasks. Full model rows, corrected image/language target definitions, interventions, exact identity checks, and separate trajectory variation are in [Supplementary Table S4](tables/v0.4/table-s4-vla.md).

Full precision and source selectors: [table-4-vla-main.json](tables/v0.4/table-4-vla-main.json) and [provenance](tables/v0.4/table-4-vla-main.provenance.json). Descriptive republication of frozen records; no new experiments.

### Table 5. Matched clean and contrast evidence

Physical task success and paired tests in two separate matched simulation studies. Clean integration uses 50 environments (9001–9050), two controls, and five VLA checkpoints; targeted gate-input contrast uses 30 environments (9101–9130) and checkpoint 2026 only. Wilson 95% intervals describe marginal success rates, not paired effects. No model–environment pooling or equivalence claim is made.

| Study / condition | Physical successes | Wilson 95% (%) | Gate-stop episodes |
| --- | --- | --- | --- |
| Clean: each of 7 variants | 47/50 | 83.783–97.939 | 0/50 |
| Contrast: ungated, clean, moderate (each) | 29/30 | 83.330–99.409 | 0/30 |
| Contrast: strong | 0/30 | 0.000–11.351 | 30/30 |

| Paired comparison | Gains / losses | Δ (pp) | Exact p | Holm p |
| --- | --- | --- | --- | --- |
| Each VLA − each clean control (10 tests) | 0 / 0 | 0.000 | 1 | 1 |
| Moderate − clean (contrast study) | 0 / 0 | 0.000 | 1 | 1 |
| Strong − clean (contrast study) | 0 / 29 | −96.667 | 3.72529 × 10⁻⁹ | 7.45058 × 10⁻⁹ |

Gains/losses are candidate-only/reference-only physical successes; Δ is candidate minus reference. Exact two-sided McNemar tests use shared seeds. Holm families contain ten learned-versus-control comparisons in the clean study and two corrupted-versus-clean comparisons in the contrast study; the families are not pooled. Moderate and strong contrast factors are 0.5 and 0.25; the controller image is unchanged.

Strong produces 30 pre-handoff gate stops but 29 additional failures because clean already fails seed 9111. Unreached later phases are not successful; their absence of physical-failure labels is truncation, not safer or more reliable manipulation. Clean failures 9004, 9007, and 9043 are shared physical-handoff certification failures, not gate errors. Complete variant rows, all paired tuples, route counts, integrity counts, and timing scope are retained in [Supplementary Table S5](tables/v0.4/table-s5-closed-loop.md).

Full precision and source selectors: [table-5-closed-loop-main.json](tables/v0.4/table-5-closed-loop-main.json) and [provenance](tables/v0.4/table-5-closed-loop-main.provenance.json). Descriptive republication of frozen records; no new experiments.

### Supplementary tables

- [S1 — Component roles and authority boundaries](tables/v0.4/table-s1-roles.md), supplementing Method 3.1 and manual Figure 1.
- [S2 — Expanded recovery and registry comparisons](tables/v0.4/table-s2-recovery.md), supplementing Table 2 and Figure A.
- [S3 — Severity, exclusive failures, and selected diagnostics](tables/v0.4/table-s3-robustness.md), supplementing Results 5.2–5.3 and Figures A/B.
- [S4 — Full offline classifier and modality records](tables/v0.4/table-s4-vla.md), supplementing Table 4 and Figure C.
- [S5 — Full clean/contrast outcomes, route counts, and paired tests](tables/v0.4/table-s5-closed-loop.md), supplementing Table 5 and Figures E/F.
- [S6 — Historical Intel/OpenVINO component timing](tables/v0.4/table-s6-intel.md), supplementing Results 5.9; not corrected-model or end-to-end deployment evidence.

Full supplementary captions and block headers are part of those versioned tables. The [table inventory](tables/v0.4/table-inventory.json) supplies exact source/output hashes and disposition; all original numerical records remain accessible. No full numerical table is duplicated as a main-paper figure.

## Internal source notes and citation QA — not manuscript prose

The M-labels are editorial provenance links, not invented external publications. They make technical claims inspectable in this source version and can be converted to reproducibility/supplement references during typesetting. All repository paths below are interpreted at the frozen base `c0cfc8ed85590549769e337e1e9753f0282e7005`; line/function anchors are source-location aids, not evidence of a new run. The [evidence matrix](../docs/research/paper-evidence-matrix.md) uses evidence letters A–P, and the [claim ledger](../docs/research/paper-claim-ledger.md) uses claims S1–S10.

<a id="m1"></a>
**M1 — Task, graph, execution order, and nominal environment.** [Planner](../src/mise/planner.py), especially `validate_plan_graph`, `RuleBasedPlanner`, and goal-only dependency construction at lines 223–238; [full-task controller](../src/mise/full_task.py), `_SIGNATURES`, `validate_full_plan`, `create_full_env`, and registered order at lines 732–750; [vision geometry](../src/mise/full_vision.py). Supports S2–S3. The goal-only DAG and the specialized preparation schedule are not interchangeable.

<a id="m2"></a>
**M2 — Learned classifier, supervision, and gate semantics.** [Network and tokenizer](../src/mise/learning/vla_planner.py); [runtime preprocessing](../src/mise/learning/vla_runtime.py); [collection](../scripts/collect_full_task_data.py), saved `active_step.id` at lines 131–134; [dataset construction](../scripts/build_vla_planner_dataset.py), phase and incompatible-command labels; [authorization implementation](../src/mise/full_task.py), lines 652–721. Supports S1 and the qualified multimodal/closed-loop claims. ImageNet normalization uses means (0.485, 0.456, 0.406) and standard deviations (0.229, 0.224, 0.225); this is an implementation fact, not a claim from the ResNet paper.

<a id="m3"></a>
**M3 — Deterministic motion and online endpoint checks.** [Full-task controller](../src/mise/full_task.py), `_MotionProgram`, preparation functions, and `_verify_step` at lines 537–585; [robot kinematics](../src/mise/kinematics.py); [visual detections](../src/mise/full_vision.py). Supports S2 and S4. In particular, `_verify_step` lines 561–564 record commanded pick/handoff transitions rather than independently checking a secure physical transfer.

<a id="m4"></a>
**M4 — Recovery authority and limits.** [Supervisor](../src/mise/supervisor.py), `RecoveryCandidate.expected_cost` and `RecoverySupervisor.decide`; [default registry and handler](../src/mise/full_task.py), lines 221–227 and 605 onward. Default spoon metadata are success/duration/extra-cost (0.95, 14 s, 0) and (0.90, 16.5 s, 0.5); fork metadata are (1.0, 18 s, 0). Success threshold is 0.6; default feasibility/preservation flags are declared true with evidence count 1. No claim of statistical calibration or online feasibility proof follows from these metadata. Supports S4 with the recovery qualifications in the ledger.

<a id="m5"></a>
**M5 — Independent physical predicates.** [Evaluator](../src/mise/evaluation.py), lines 173–302, and [scene configuration](../configs/full_evaluator.yaml). Drawer fraction/hold are 0.80/0.5 s, handoff hold is 1 s, and the grasp-force cutoff is 0.001. The evaluator and runner jointly determine success; symbolic completion is insufficient. Supports S5. The configuration's validation flags concern the simplified scene, not measured real-hardware validity.

<a id="m6"></a>
**M6 — Training correction, frozen fits, and offline populations.** [Reproducibility audit](../docs/research/vla-reproducibility-audit.md), [five-seed protocol](../eval/research/vla_reproducibility_five_seed_protocol.yaml), [five-seed report](../docs/research/vla-five-seed-reproducibility.md), [fresh-holdout protocol](../eval/research/vla_fresh_holdout_protocol.yaml), and [fresh-holdout report](../docs/research/vla-fresh-holdout.md). Evidence I–K; S6–S7. The 24 represented fresh trajectories exclude failed source seed 8024. Five fits quantify training variability on shared data, not five independent trajectory populations.

<a id="m7"></a>
**M7 — Matched clean closed-loop design and implementation isolation.** [Frozen protocol](../eval/research/vla_closed_loop_50_protocol.yaml), [runner](../scripts/run_vla_closed_loop_50.py), [report](../docs/research/vla-closed-loop-five-seed.md), [analysis](../artifacts/research/vla_closed_loop_50_analysis.json), and [final audit](../artifacts/research/vla_closed_loop_final_audit.json). Evidence M; S5 and S8. Environment seeds 9001–9050 are shared across the seven variants. The source records 50 matched environments, not 350 independent environments. The evaluator state is used for scoring; the gate callback returns only prediction-related fields to the controller.

<a id="m8"></a>
**M8 — Offline shift scan and targeted gate-only contrast intervention.** [Offline protocol](../eval/research/vla_ood_protocol.yaml), [offline report](../docs/research/vla-ood-robustness.md), [targeted protocol](../eval/research/vla_closed_loop_contrast_protocol.yaml), [targeted report](../docs/research/vla-closed-loop-contrast.md), and [targeted final audit](../artifacts/research/vla_closed_loop_contrast_final_audit.json). Evidence L and N; S9. The closed-loop study uses training seed 2026 and environment seeds 9101–9130. It preserves separate gate RGB, controller-render traces, and matched execution-prefix checks; later unexecuted frames are not treated as missing matched observations. The closed-loop endpoint must distinguish gate stops from additional failures relative to clean.

<a id="m9"></a>
**M9 — Recovery chronology and negative confirmation.** [Recovery evidence audit](../docs/research/paper-recovery-evidence-audit.md), [dwell development](../docs/research/experiment-8c-dwell-development.md), [dwell confirmation](../docs/research/experiment-8c-dwell-confirmation.md), [frozen dwell-confirmation protocol](../eval/research/handoff_dwell_confirm_protocol.yaml), and evidence A–H in the [matrix](../docs/research/paper-evidence-matrix.md). Supports qualified recovery claims and S10. Registry-restriction comparisons also remove the default fork candidate; they do not isolate a ranking-policy effect. Retrospective scripts and timestamps are not proof of preregistration. The readiness and intervention endpoints remain separate.

<a id="m10"></a>
**M10 — Claim control, statistics, and archived provenance.** [Evidence matrix](../docs/research/paper-evidence-matrix.md), [claim ledger](../docs/research/paper-claim-ledger.md), [statistical audit](../docs/research/paper-statistical-audit.md), [positioning](../docs/research/paper-positioning.md), [archive receipt](../docs/research/paper-evidence-archive.md), and [archive manifest](../artifacts/research/paper_evidence_archive_manifest.json). The archive retains 78 original text/JSON evidence files, not every large raw trajectory or historical weight. Historical ACT smoke records do not bind checkpoint bytes; some early controller-source linkage remains incomplete. Archiving numerical records does not repair those gaps. Evidence O–P is ancillary, not a main performance claim.

### Current citation and publication review

The [reference audit](reference-audit-v0.4.md) controls the v0.4 bibliographic corrections and unresolved metadata, without editing earlier literature notes. The [author-review inventory](author-review-inventory-v0.4.md) controls asset disposition, caption review, declaration placeholders, and the deferred detailed-PDF plan. Earlier planning documents and publication packages remain immutable historical records. This version includes an Abstract; no author-review PDF or publisher template is generated in this phase.

### Additional v0.2 evidence notes

These source notes refer to the immutable research tree at `c9e89153fe4fcde1afa4720f800f681efcbad108`. Per-figure/table provenance provides machine-readable field selectors and source hashes; prose rounding does not replace full-precision structured data. All derived statistics use existing observations, not new experiments.

<a id="n1"></a>
**N1 — Split, five fits, fresh trajectories, and bounded modality diagnostics.** [Split audit](../artifacts/research/vla_split_audit.json); [fixed-split aggregate](../artifacts/research/vla_five_seed_reproducibility.json), `per_seed`, `across_model_seed`, and independent trajectory counts; [fresh aggregate](../artifacts/research/vla_fresh_holdout_five_seed.json), `source_outcomes`, `per_model_seed`, `model_seed_variation`, `trajectory_variation`, and `figure_data`; [fresh audit](../artifacts/research/vla_fresh_holdout_audit.json); [training protocol](../eval/research/vla_reproducibility_five_seed_protocol.yaml); [fresh protocol](../eval/research/vla_fresh_holdout_protocol.yaml). Reports: [five-seed](../docs/research/vla-five-seed-reproducibility.md) and [fresh](../docs/research/vla-fresh-holdout.md). The fresh report's historical untracked-JPEG warning is superseded by the later archived state; all 3,360 JPEGs are tracked. Figure C/Table 4 extraction retains failed source 8024 and the distinction between model SD and trajectory variation.

<a id="n2"></a>
**N2 — Matched recovery and registry restrictions.** [Recovery comparison](../artifacts/research/recovery_comparison_100.json), `variants.{none,blind_retry,adaptive}` and `results[].{seed,success,randomization,recovery_attempts}`; [candidate ablation](../artifacts/research/recovery_candidate_ablation_100.json), `variants.{direct_only,cautious_only}.results[]`; [baseline protocol](../eval/research/baseline_100.yaml); [recovery audit](../docs/research/paper-recovery-evidence-audit.md). Table 2 computes exact matched tests from existing rows; no prospective multiplicity family is invented. The [archive receipt](../docs/research/paper-evidence-archive.md) resolves numerical-file availability, not historical source binding or preregistration.

<a id="n3"></a>
**N3 — Physical severity, visibility diagnostic, and selected traces.** [Severity](../artifacts/research/robustness_severity_100.json), `variants[level].results[].{seed,success,failure}`; [visibility diagnostic](../artifacts/research/perception_visibility_ceiling_100.json), paired results and fallback episode/call counts; [fork traces](../artifacts/research/fork_recovery_trace.json), `cases` and `fork_trace`; [fork development](../artifacts/research/fork_recovery_dev_10.json); [handoff traces](../artifacts/research/handoff_trace.json), `results[].{seed,severity,classification}`; [severity protocol](../eval/research/robustness_100.yaml); [recovery/trace audit](../docs/research/paper-recovery-evidence-audit.md). The publication mapping keeps combined fork/handoff failure exclusive rather than double-counting it; unknown raw categories must trigger review, not silent omission.

<a id="n4"></a>
**N4 — Readiness and negative interventions.** [Development features](../artifacts/research/handoff_proprioception_dev_2x.json), [confirmation features](../artifacts/research/handoff_readiness_confirm_100.json), `results[].phase_features.receiver_grasp.end_actual_std` conditional on `reached_handoff`; [frozen threshold](../eval/research/handoff_readiness_threshold.yaml); [confirmation summary](../artifacts/research/handoff_readiness_confirm_summary.json), TP/FP/TN/FN and Wilson fields; [negative regrasp development](../artifacts/research/handoff_gate_dev_20.json); [dwell development analysis](../artifacts/research/handoff_stability_dwell_dev_20_analysis.json); [dwell confirmation raw](../artifacts/research/handoff_dwell_confirm_100.json) and [analysis](../artifacts/research/handoff_dwell_confirm_100_analysis.json), `variants`, `paired_comparisons`, and `primary_inferential_result`; [frozen confirmation protocol](../eval/research/handoff_dwell_confirm_protocol.yaml). The [confirmation report](../docs/research/experiment-8c-dwell-confirmation.md) and [audit](../docs/research/paper-recovery-evidence-audit.md) preserve unsuccessful primary inference, stale raw-schema metadata, and seed-reuse qualifications.

<a id="n5"></a>
**N5 — Offline OOD.** [Aggregate](../artifacts/research/vla_ood_five_seed.json), `conditions[].per_model_seed`, `per_class`, `failure_analysis`, and all `figure_data` matrices; [input audit](../artifacts/research/vla_ood_input_audit.json); [protocol](../eval/research/vla_ood_protocol.yaml); [paraphrase templates](../eval/research/vla_ood_paraphrases.json); [report](../docs/research/vla-ood-robustness.md). Ordered predictions reside in the 24 frozen `artifacts/research/vla_ood_per_condition/` JSONs. No clean per-record prediction array is reconstructed or invented. Percentages are scaled only for display; class/trajectory drops retain their sign.

<a id="n6"></a>
**N6 — Clean matched closed loop and qualitative sequence.** [Aggregate](../artifacts/research/vla_closed_loop_50.json), `episode_files[].{path,sha256}`; [analysis](../artifacts/research/vla_closed_loop_50_analysis.json), `variants`, `paired_comparisons`, `figure_data`, `model_seed_variation`, and `direct_object_write_audit`; [final audit](../artifacts/research/vla_closed_loop_final_audit.json); [protocol](../eval/research/vla_closed_loop_50_protocol.yaml); [runtime provenance](../artifacts/research/vla_closed_loop_sanity_99992.json); [fixed visualization manifest](../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json); [saved episode](../artifacts/research/vla_closed_loop_50_episodes/seed_9001_vla_2026.json). Figure E reads actual per-call latencies, not simulated durations or interpolated unsaved calls. Figure G uses only manifest-linked PNGs verified against file/pixel hashes.

<a id="n7"></a>
**N7 — Single-checkpoint gate-only contrast.** [Aggregate](../artifacts/research/vla_closed_loop_contrast.json); [analysis](../artifacts/research/vla_closed_loop_contrast_analysis.json), `variants`, `paired_comparisons`, `isolation`, and `figure_data`; [final audit](../artifacts/research/vla_closed_loop_contrast_final_audit.json); [protocol](../eval/research/vla_closed_loop_contrast_protocol.yaml); [report](../docs/research/vla-closed-loop-contrast.md). Exact gate-image manifests: [clean](../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_clean/manifest.json), [moderate](../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_moderate/manifest.json), [strong](../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_strong/manifest.json). Figure F uses existing `frames[3]` native images; it generates no new corrupted images or future states. Rejection Wilson intervals are descriptive recomputations from retained episode counts.

<a id="n8"></a>
**N8 — Historical Intel component timing.** [Benchmark](../docs/evidence/intel/intel_vla_openvino_benchmark.json), platform/runtime/IR hashes and `results[].{full_device_name,inference_precision_hint,warmup_iterations,benchmark_iterations,latency_mean_ms,latency_p50_ms,latency_p95_ms}`; [measurement script](../scripts/benchmark_vla_intel.py); [export manifest](../artifacts/models/vla_planner_v1/openvino/model_manifest.json); [VLA evidence audit](../docs/research/paper-vla-evidence-audit.md). These refer to the contaminated historical prototype, not corrected checkpoints. The benchmark's sampled accuracy and FPS reciprocal are excluded from main performance claims.

<a id="n9"></a>
**N9 — Historical ACT development and archive limits.** [v1 smoke](../artifacts/eval/full_task_smoke_63000.json), [v2 smoke](../artifacts/eval/full_task_v2_smoke_63000.json), saved training logs/manifests listed in the [archive manifest](../artifacts/research/paper_evidence_archive_manifest.json), and [VLA evidence audit](../docs/research/paper-vla-evidence-audit.md); [mug-only context study](../docs/evidence/learned-act-context-validation.json). Smokes share one environment and lack embedded evaluated-checkpoint hashes. The archive's 78 original evidence files preserve numerical provenance without claiming complete large-weight/raw-trajectory replication. No new learned-policy comparison is inferred.

### Additional v0.3 interpretation checks

<a id="n10"></a>
**N10 — Retained targets and lagging phase estimates.** The [causal evaluator](../scripts/evaluate_vla_planner_causal.py), especially construction of `visual_counterfactual` by changing only the image field, `visual_cf_labels`, and separate matching/blocked targets, retains the original phase label during different-phase image replacement. The [saved seed-9101 strong episode](../artifacts/research/vla_closed_loop_contrast_episodes/seed_9101_vla_strong.json) and the remaining 29 strong episode wrappers in the [frozen contrast episode directory](../artifacts/research/vla_closed_loop_contrast_episodes/) record predictions 1, 1, 2, 2 at eligible phases 1, 2, 3, 4. The [v0.3 audit](manuscript-audit-v0.3.json) records the exact decision-field selectors and source hashes used to verify that sequence without rerunning inference. It is a lag relative to completed phase 3 at rejection, not a temporal decline from the previous prediction. These checks clarify existing observations; no new outcome or counterfactual execution is introduced.

## Editorial contract and claim boundaries — author-review support

This contract is retained verbatim from v0.3, apart from its relocation after the manuscript and provenance notes. It is an author-review control, not an additional scientific contribution.

### Terminology contract

| Preferred term | Exact meaning in this paper |
| --- | --- |
| Task-specific vision–language progress gate | Seven-class RGB/text classifier whose prediction is interpreted by a fixed authorization rule. “VLA gate” is used only in this narrow sense, not as a synonym for a general-purpose vision–language model or a learned motor policy. |
| Controller phase | Recorded execution phase supplying the classifier's supervision; not independently annotated physical completion or an optimal next action. |
| Validated task graph / DAG | Directed acyclic graph constructed by a bounded rule-based parser and checked against registered execution constraints. It is not generated by the classifier. |
| Deterministic camera-guided skill controller | Registered motions parameterized using calibrated images, robot kinematics, joint state, and action history. Images are sampled for preparation and checks; this is not continuous visual servoing or learned low-level control. |
| Online verification | Implemented camera-based endpoint checks, distinguished from branches that merely record commanded pick/handoff transitions. |
| Bounded adaptive recovery | Deterministic selection among finite registered corrections under attempt and time budgets; neither learned recovery nor unrestricted replanning. |
| Independent physical evaluation | Logically separate, privileged simulation-state scoring, without feedback to the gate or motion controller. Independence does not mean a process-level security sandbox. |
| Fail-closed rejection | Immediate termination of further skill authorization after an unacceptable prediction. It is not a proof of safe stopping or successful recovery. |
| Clean compatibility | No observed degradation in the specified matched sample; not benefit, necessity, equivalence, or noninferiority. |
| Within-task generalization / gate-input shift | Respectively, fresh nominal trajectories from the same task family and a named intervention on the classifier input. Neither implies arbitrary task, language, object, or real-world transfer. |

### Claim boundaries

- The contribution is a simulation-based systems integration and empirical analysis of a registered bimanual table-setting task, not a new foundation model, general planner, motor-learning algorithm, or formal assurance method.
- Learned classification, deterministic authorization, graph validation, physical control, online verification, recovery, and physical scoring remain separate authorities. A legal symbolic transition is not a physical-success certificate.
- Five-model clean matching establishes only the observed compatibility in that sample. The targeted closed-loop contrast study concerns one frozen checkpoint and corrupts only its input; it does not test five-model closed-loop robustness or corruption of the controller's own perception.
- Offline records share images and source trajectories. The fresh offline population is conditioned on successful source collection. Model-seed variability, trajectory variability, and paired environment variability must not be treated as interchangeable uncertainty estimates.
- Recovery evidence is task- and revision-specific. Candidate restrictions change the available registry, not just the ranking rule. A useful readiness diagnostic does not establish an effective corrective intervention; the primary dwell-intervention confirmation did not establish benefit.
- Historical ACT smoke tests and Intel/OpenVINO timings are ancillary development/deployment records, not competitive learned-policy baselines, corrected-checkpoint hardware validation, or end-to-end robot throughput.
- No claim of priority for combining learning with constraints or feedback is made. There is no matched evaluation against the literature comparators below, no formal safety proof, and no real-robot manipulation validation.

These boundaries follow the [claim ledger](../docs/research/paper-claim-ledger.md), [positioning decision](../docs/research/paper-positioning.md), and [statistical audit](../docs/research/paper-statistical-audit.md). The older documents' “local-only” availability labels are superseded only by the subsequent [archive receipt](../docs/research/paper-evidence-archive.md); their scientific qualifications remain applicable.
