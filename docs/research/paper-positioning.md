# MISE journal manuscript foundation

Prepared 2026-09-29 from verified research HEAD `0b12af567f6823d43ecd19883000e1a17832ea54`, “Synthesize journal evidence and audit paper claims.” No new experiments, inference, training, figure generation, or full manuscript were performed for this foundation. This document proposes positioning and section outlines; it does not revise the frozen experimental record.

Authority: the [evidence matrix](paper-evidence-matrix.md), [claim ledger](paper-claim-ledger.md), [statistical audit](paper-statistical-audit.md), [reviewer-risk audit](paper-reviewer-risk-audit.md), and now the [evidence archive](paper-evidence-archive.md). External comparisons are grounded in the [literature review matrix](literature-review-matrix.md). Evidence letters A–P and claim IDs S1–S10 below refer to those existing documents. Their historical “local-only” labels remain accurate at their original cutoff; the archive records the subsequent change in availability, not a change in outcomes or experimental rigor.

Archive receipt: commit `d9b0291b1b0dfa2226ff7e9822d031f2274541d7` preserves all 78 original files (3,357,479 bytes), the manifest and archive note. All original hashes were checked against staged Git blobs before committing. No existing tracked file was changed. This makes the saved numerical evidence available from Git; it does not close the documented historical source/weight-binding gaps or archive every large replication asset.

## Positioning decision

Write a **simulation-based systems and empirical analysis paper**, not a new generalist VLA, learned motor policy, general task planner, or formal safety method. The principal question is what happens when a small learned progress authorizer is inserted into an already competent, constrained executor—and which failures this division of responsibility exposes or introduces.

Strongest defensible novelty: the particular audited integration and its matched evidence connecting offline progress classification, boundary-level authorization, and independent physical completion in a bimanual task. The clean and corrupted studies distinguish compatibility from added benefit, and fail-closed behavior from successful recovery. This is an empirical contribution of this system, **not an established claim that no earlier system combined these ingredients**.

Why the narrower claim is necessary:

- Skill grounding, feedback-conditioned planning, constraint checking, and recovery already have close precedents: SayCan, Inner Monologue, DoReMi, PRoC3S, and REFLECT. Their primary-source records are in the matrix; MISE does not introduce these general ideas.
- ACT/ALOHA, Mobile ALOHA, RDT-1B, and generalist VLAs learn motor actions. MISE's successful full-task controller does not. Its local ACT smoke failures are development evidence, not a competitive evaluation of those methods.
- Multi-task simulation evaluation and robustness analysis already exist. MISE contributes a narrower controlled case study; it cannot claim benchmark breadth or sim-to-real validity from LIBERO, RoboTwin, VLABench, or SIMPLER.
- Real CPU/iGPU/NPU classifier timings support a historical component-deployment note, not real-robot evidence, current-model hardware validation, or an algorithmic novelty claim.

## Three candidate titles

1. **Recommended:** “MISE: A Simulation Study of Constrained Vision–Language Progress Gating for Bimanual Manipulation.” Clearly identifies the learned role, application, and simulation scope without implying efficacy superiority.
2. “From Progress Classification to Physical Completion: Auditing a Hybrid Bimanual Manipulation System in Simulation.” Stronger analysis emphasis; less emphasis on the MISE system name.
3. “Clean Compatibility and Visual Failure Boundaries of a Vision–Language-Gated Bimanual Executor.” Centers the strongest controlled findings but leaves recovery largely outside the title.

Avoid “robust,” “safe,” “general-purpose,” “end-to-end,” and “state-of-the-art” in the title. “Verified” would require an immediate distinction between empirical predicate checks and formal verification; the recommended title avoids that ambiguity.

## Final central hypothesis

**Within a fixed bimanual manipulation task, a learned vision–language progress gate can be compatible with nominal constrained deterministic execution, but high offline classification accuracy is insufficient to establish reliable physical completion: the tested strong-contrast shift at the gate can block otherwise executable transitions, while independent physical verification can reject symbolic completion.**

This is a retrospective organizing hypothesis synthesized from existing studies, not a newly preregistered omnibus hypothesis. It must not be presented as a confirmed noninferiority claim or a universal law about VLAs.

| Hypothesis component | Existing evidence | Permitted conclusion |
| --- | --- | --- |
| Nominal integration compatibility | M / S8: 50 matched environments, seven variants, 350 episodes; every variant 47/50, no learned-gate rejections | No observed clean success degradation in this sample; no incremental benefit, necessity, equivalence, or noninferiority established |
| Offline scores do not certify physical completion | K: mean 97.333% record accuracy on 24 fresh represented trajectories, none perfectly classified; M: independent physical failures despite completed steps | These endpoints must be reported separately; do not estimate a general accuracy-to-success relationship from these studies |
| Gate-input sensitivity can become a system-level failure | N / S9: model 2026, 30 matched environments; clean/moderate 29/30, strong contrast 0/30 | Strong gate-only contrast caused 30 stops and 29 additional task failures; not an all-model or real-camera result |
| Verification is not recovery efficacy | G–H / S10: readiness signal confirmed under its stated point criteria; primary dwell efficacy confirmation failed | A useful diagnostic signal does not by itself establish that a chosen intervention improves outcomes |

## Final main contributions

1. **An explicitly constrained hybrid execution architecture.** Specify the interface between a task-specific RGB/text progress classifier, a validated rule-based task graph, deterministic camera-guided bimanual skills, online verification, bounded registered recovery, and an independent physical evaluator. Contribution type: implemented systems integration and disclosed information boundaries, not a new general planning or control algorithm. Evidence: S1–S5, A–B, M–N.
2. **A traceable evaluation separating learning, authorization, and physical success.** Combine the corrected training/split audit, five frozen model fits, 24 fresh represented source trajectories, and 350 clean closed-loop episodes on 50 matched environments. Report high but imperfect offline performance and identical observed clean physical outcomes without claiming the gate improves success. Evidence: I–M; model variation is not an environment-level confidence interval.
3. **A controlled demonstration of a gate-induced visual failure boundary.** Link the retained offline contrast weakness to a preregistered, one-checkpoint, gate-only contrast study: 120 episodes on 30 matched environments, with 29/30 clean versus 0/30 strong-contrast completion and recorded illegal phase predictions. Evidence: L–N; the offline scan motivated the targeted study, so do not call it an unselected test of all possible shifts.
4. **An archived recovery benefit-and-limits analysis.** Preserve the matched nominal recovery result (15/100 disabled or blind retry versus 96/100 adaptive), candidate-registry restrictions, physical perturbation failures, and unsuccessful handoff intervention confirmation as distinct studies. Contribution type: auditable evidence about bounded deterministic recovery, including negative findings—not learned recovery, proven optimal ranking, or a handoff cure. Evidence: A–H and the new archive; earlier studies remain retrospective where their chronology does not establish preregistration.

Contribution 4 supports the architecture but must not displace contributions 2–3 with a generic reliability claim. Historical ACT and Intel results belong in limitations/supplementary context, not additional headline contributions.

## Exact scope and limitation statement

> MISE is evaluated on one registered table-setting task family with two simulated SO-101 arms in MuJoCo, bounded scene randomization, primitive objects and calibrated visual fiducials. A seven-class RGB/text classifier authorizes execution progress; a bounded rule-based parser supplies the task graph, and deterministic skills generate motor commands. Online camera checks drive finite predefined recovery, while privileged object/contact state is reserved for independent physical scoring in the principal execution studies. The evidence does not establish arbitrary language understanding, general task planning, learned full-task motor control, formal safety, real-robot performance, or broad object/scene transfer. Five-model clean closed-loop matching shows no observed degradation, not benefit or equivalence; the targeted closed-loop contrast study evaluates one checkpoint. Fresh offline data are conditioned on successful source trajectories. Recovery benefits are task- and revision-specific; readiness detection did not yield a confirmed dwell-intervention benefit. Historical ACT smoke tests are not competitive learned-policy baselines, and Intel timings measure a legacy classifier component rather than the corrected models or the end-to-end robot system.

Additional provenance limits remain after archival: historical timestamps do not establish preregistration; ACT smoke results do not bind the evaluated checkpoint bytes; numerical records and manifests do not substitute for every large raw trajectory or historical weight file. State these restrictions wherever the corresponding evidence is used.

## Closest competing approaches and missing comparisons

These are **conceptual comparators, not methods measured head-to-head in MISE**. See each matrix entry for primary sources and evaluation details.

| Comparator | Closest overlap | Exact distinction / unanswered question |
| --- | --- | --- |
| DoReMi | Learned visual monitoring constrains execution | Generated constraints are checked during skills and can trigger replanning; MISE uses a fixed progress acceptance rule at six boundaries and stops on mismatch. No matched efficacy comparison exists. |
| SayCan / Inner Monologue | Grounded skill sequencing and execution feedback | They use language-model planning with skill feasibility or feedback; MISE's graph comes from a bounded parser, not the learned classifier. MISE has not shown that learning is necessary for the canonical graph. |
| PRoC3S / PDDLStream | Symbolic/continuous constraints and feasibility checks | These address plan/parameter search beyond MISE's registered DAG and correction primitives. Graph validity in MISE is not a proof of physical feasibility or safety. |
| REFLECT / B2FF | Explicit failures, diagnosis, correction | MISE uses predefined camera checks and deterministic recovery candidates rather than open-ended failure explanation or milestone-conditioned learned motor recovery. Different observability and evaluation setups prevent numerical ranking. |
| ACT/ALOHA / Mobile ALOHA / RDT-1B | Coordinated bimanual manipulation | These learn action sequences and include real-robot evidence. MISE isolates a progress gate above deterministic motor execution; its two same-seed ACT smoke failures cannot establish superiority. |
| RoboTwin / LIBERO / VLABench / SIMPLER | Structured evaluation and robustness | They cover broader tasks or validate simulation against real robots. MISE supplies within-task matched attribution, not their breadth or external validity. |
| SmolVLA / OpenVINO tooling | Efficient inference/deployment | SmolVLA learns action chunks; OpenVINO is runtime infrastructure. MISE's legacy classifier timing is not a matched efficiency comparison with a VLA motor policy. |

Literature gaps must be framed as **questions left open by this review and by MISE**, not universal claims that prior work lacks them:

- The selected literature uses different learning/control/verification interfaces; there is no directly comparable MISE-task evaluation in this repository. Whether its completed-phase-plus-DAG rule offers useful capability over an ungated executor remains unresolved.
- Failure detection, stopping, diagnosis, replanning, and recovery efficacy need separate endpoints. MISE provides evidence of their separation but does not solve recovery under gate-input corruption.
- Clean performance, shifted offline scores, and physical success are not interchangeable. The literature already studies robustness; MISE's specific value is its retained matched gate-only intervention, not discovering distribution shift.
- Strong real-robot and multi-task papers expose MISE's external-validity gap. No simulation-only analysis can close it by citation.
- Runtime documentation does not establish corrected-model deployment or deadline guarantees. A literature review cannot replace those missing measurements.
- This is a focused review with a recent-preprint check, not an exhaustive survey. Classical supervisory-control/formal-assurance literature and rapidly changing recovery/VLA preprints warrant a fresh targeted check before any priority claim or submission. No additional experiment is authorized here.

## Recommended journal-paper narrative

1. Open with the distinction between recognizing progress, authorizing a transition, executing motion, and certifying a physical outcome. Motivate a modest, inspectable systems question rather than general robot intelligence.
2. Place the architecture against existing skill-grounding, monitoring, and constrained-planning methods. Show exactly what is learned and what is fixed; make the ungated comparator central.
3. Explain evidence quality before presenting success rates: corrected objective contamination, frozen checkpoints, trajectory rather than frame units, independent scoring, versioned protocols, and newly archived historical results.
4. Present clean compatibility, then the targeted contrast failure as the principal paired empirical story. Keep the 350-episode and 120-episode studies separate; do not pool their different environment blocks.
5. Use recovery as supporting systems evidence: substantial saved nominal improvement, severity degradation, and the distinction between a predictive readiness signal and an intervention that failed confirmation. Negative findings belong in the main argument.
6. Close with scope: the learned gate has no demonstrated clean task-success advantage; failure modes remain; historical ACT/Intel evidence is ancillary. Recommend a systems/evaluation-oriented journal framing without promising acceptance or selecting a venue on reputation alone.

Use the existing [figure plan](paper-figure-plan.md) and [table plan](paper-table-plan.md); do not create additional figures or duplicate every plotted value in text. The strongest overview is an authority-boundary diagram, with the independent evaluator shown as a separate scoring path rather than a controller input.

## Introduction outline only

### I.1 Problem: four distinct success claims

- Motivate progress recognition, legal skill authorization, physical execution, and outcome certification as separate endpoints.
- Cite the matrix's VLA/bimanual and feedback-monitoring groups; do not imply existing methods ignore failures.
- Use M/S5 as the motivating MISE example: all symbolic steps can finish while physical handoff certification fails.

### I.2 Research gap at the interface

- Contrast generalist action generation and LLM planning with a small learned gate attached to a fixed executor.
- Ask what the gate changes under clean matched scenes and under a corruption isolated to its own input.
- Acknowledge that the canonical task is already executable without the gate; usefulness is an open question, not the premise.

### I.3 Bounded system and hypothesis

- Introduce the registered table task, two simulated arms, fixed DAG, deterministic skills, and separate scoring path.
- State the central hypothesis above as retrospective synthesis; point to the original study-specific protocols for prospective commitments.
- Outline the main empirical anchors: 47/50 in every clean variant; 29/30 clean versus 0/30 strong contrast for one model. Include units and avoid equivalence language.

### I.4 Contributions and scope

- Use the four contribution bullets above, with recovery chronology qualified.
- End the introduction with simulation-only, task-specific scope and a brief navigation sentence. No claim of a new foundation model or formal guarantee.

## Related Work outline only

### RW.1 Learned action generation versus learned authorization

- RT-1, RT-2, OpenVLA, pi0; ACT/ALOHA, Mobile ALOHA, and RDT-1B for bimanual motor learning.
- Compare output spaces, learned components, and physical evaluation domains, not unmatched headline success rates.
- Position MISE as progress classification/authorization; local ACT development is not a literature baseline result.

### RW.2 Hierarchy, executable constraints, and hybrid systems

- SayCan, Code as Policies, VoxPoser, PRoC3S, PDDLStream: skill grounding, generated programs, spatial constraints, and task/motion search.
- State MISE's smaller scope: bounded parsing, fixed registered skills, validated dependencies/resources, and a fixed completed-phase acceptance rule.
- Do not present deterministic execution or a task graph as novel in isolation.

### RW.3 Feedback, verification, and recovery

- Inner Monologue, DoReMi, REFLECT, B2FF, and the matrix's recent SO-101 failure/recovery preprint.
- Distinguish checks before a skill, monitoring during execution, failure explanation, physical scoring, and outcome-improving recovery.
- Explain MISE's boundary-only gate, separate deterministic recovery, and independent privileged evaluation; acknowledge lack of a formal guarantee or successful contrast recovery.

### RW.4 Robustness and evaluation validity

- RoboTwin, LIBERO, VLABench, SIMPLER, and the reviewed real SO-101 failure study.
- Compare task diversity, perturbation location, repeated units, and simulation/real-world validation.
- Position matched MISE environment blocks as internal attribution, not broad external validation; cite negative confirmation alongside nominal success.

### RW.5 Efficient deployment, narrowly scoped

- SmolVLA for efficient learned control and asynchronous action execution; official OpenVINO documentation for inference modes and measurement boundaries.
- Separate academic methods from vendor documentation. Report no cross-paper speed ranking.
- Keep the legacy Intel component note supplementary unless the chosen journal requires implementation detail.

## Method section outline only

### M.1 Task definition and information boundaries

- Define the single table-setting task, objects, passive drawer, two simulated arms, and physical completion predicates.
- Tabulate observations and authority: classifier sees RGB/text; deterministic controller uses calibrated RGB, robot joints and action history; independent evaluator reads privileged object/contact state for scoring.
- Explicitly segregate privileged visibility-diagnostic experiments from the principal deployable-policy path.
- Sources: `src/mise/full_task.py`, `full_vision.py`, environment/evaluator implementation and M/N isolation audits; F1/T1 in the existing plans.

### M.2 Bounded parser and validated execution graph

- Specify `RuleBasedPlanner`, supported command/skill vocabulary, dependency and resource checks, rejection of unsupported commands, and registered parallel drawer/mug execution.
- Distinguish seven symbolic nodes from six authorization boundaries. Separate the executor's serialized preparation order from the DAG's required edges; do not invent a total-order dependency graph.
- Explain both-arm reservation for handoff. Do not claim arbitrary collision-free scheduling or measured parallel speedup.
- Sources: `src/mise/planner.py`, `full_task.py`, Phase-4 protocol.

### M.3 Learned progress classifier and training contract

- Specify ResNet18 image features, masked mean-pooled learned token embeddings, fused seven-class output (WAIT plus phases 1–6), restricted vocabulary and input preprocessing.
- Explain trajectory-level split accounting and train-only class weights. Disclose and quarantine the superseded prototype's use of global label counts.
- List frozen model seeds and validation-based checkpoint selection; distinguish known test trajectories from the fresh success-conditioned source block.
- Sources: `src/mise/learning/vla_planner.py`, training/split protocols, I–K.

### M.4 Boundary authorization semantics

- For eligible phase `e`, classifier prediction `p`, and `c = max(completed phases in 1..6)` when defined, describe acceptance exactly as `p == e` or `p == c`. The validated execution graph/controller supplies the legal next step; the classifier does not generate a plan.
- Parallel mug node 7 is excluded from `c`; WAIT or any other prediction rejects. Confidence is recorded, not thresholded; there is no gate retry loop.
- Gate calls occur at preparation boundaries, not on every motor tick or recovery action. Explain the completed-progress route without calling it exact next-skill accuracy.
- Sources: `src/mise/full_task.py` authorization block; M/N decision traces.

### M.5 Deterministic execution, online verification, bounded recovery

- Describe registered camera-guided motor segments and camera-visible checks; map failure conditions to candidate feasibility, declared cost and finite attempt budgets.
- State that candidates are predefined motions and selection is deterministic. No persistent recovery memory was supplied in the reported journal recovery/clean/contrast studies.
- Distinguish fail-closed gate rejection from a corrective physical recovery; no remedy for contrast failure was evaluated.
- Sources: `src/mise/supervisor.py`, `full_task.py`, A–B; candidate restrictions alter the whole registry, not only a ranking term.

### M.6 Independent outcome certification and provenance

- Define symbolic completion versus full-task physical success, including contact provenance/retention/release checks as implemented.
- Separate the runtime observation path from privileged evaluation and integrity checks. Explain how final placements can coexist with failed handoff certification.
- Map model/code/protocol/episode identifiers to the evidence archive; list historical missing bindings rather than constructing them retrospectively.
- Sources: physical evaluator, M/N final audits, archive manifest; this is empirical verification, not a formal safety proof.

### M.7 Evaluation interface specification (not a Results draft)

- Define ungated, structural-gate, and learned-gate conditions; fixed controller and matched initial states.
- Define clean/moderate/strong contrast as gate-input-only intervention, preserving controller perception. State model 2026 and the separate 30-environment block.
- Specify record, source-trajectory, model-fit, environment and repeated-device-call units; refer statistical details to the existing audit (Wilson intervals, exact paired tests, specified Holm families).
- Keep retrospective recovery, exploratory mechanism work, and confirmatory dwell studies separate. Do not reclassify evidence or start a new run.

## Stop condition

This foundation ends at archival, focused literature review, positioning, and the three requested section outlines. No full Introduction, Related Work, Method prose, abstract, Results section, new experiment, or experiment proposal is an authorized next action. Await the user's next instruction.
