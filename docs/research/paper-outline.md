# Journal-paper outline and central story — Phase 6

Evidence cutoff: `c8e921a`. Outline only: no full paper prose, new experiment, figure rendering or literature/novelty claim. Claim IDs A–P refer to the [evidence matrix](paper-evidence-matrix.md); terminology follows the [claim ledger](paper-claim-ledger.md). Figure and table specifications are in the [figure plan](paper-figure-plan.md) and [table plan](paper-table-plan.md).

## Proposed central scientific narrative

**MISE studies how a task-specific learned vision-language progress gate can authorize a validated bimanual execution graph while camera-based verification and bounded recovery handle physical failures—and where that integration breaks.** Clean matched trials demonstrate compatibility, not improved success over the deterministic controller; fresh offline and contrast studies expose imperfect generalization and a measurable system-level visual robustness boundary.

Conceptual chain: instruction → task-specific learned progress/skill authorization → validated DAG successor → deterministic bimanual execution → verification → bounded recovery. Implementation detail must remain explicit: the bounded parser supplies the DAG independently of the learned classifier; online camera verification drives recovery, while a separate privileged evaluator scores physical outcomes and does not feed policy inputs. The learned gate does not synthesize the graph or motor actions.

Possible descriptive title: “MISE: Constrained Vision–Language Progress Gating with Verified Bimanual Execution and Bounded Recovery.” This is a working title, not a novelty assertion.

## 1. Abstract

- **Claims:** task-specific simulated integration, independent physical scoring, clean compatibility, and strong-contrast failure boundary. Fresh-trajectory accuracy may support the bounded generalization statement.
- **Evidence:** K, M, N; cite 24 represented source trajectories separately from 50 clean and 30 contrast matched environments. At most three numerical anchors: 97.333% fresh record accuracy; 47/50 for every clean variant; 29/30 clean versus 0/30 strong contrast for model 2026.
- **Figures/tables:** summarize the findings later shown in F6, F8, F9 and T4–T5; normally no abstract figure/table reference unless venue requires it.
- **Must not claim:** 1,665/10,080 independent trials, perfect generalization, VLA superiority, equivalence, real-robot validation, or five-model Phase-5 OOD. Defer local-only recovery headline numbers until archival; do not headline failed-confirmation benefit or contaminated prototype accuracy.

## 2. Introduction

### 2.1 Problem and scope

- **Claims:** authorizing a symbolic skill, executing it physically and certifying its outcome are different problems; task completion cannot be inferred from final appearance alone.
- **Evidence:** F, M, N; symbolic completion with failed handoff certification.
- **Figures/tables:** F1 overview and F3 task sequence.
- **Must not claim:** general household robotics or arbitrary instruction support.

### 2.2 Contributions and falsifiable questions

- **Claims:** disclose the information boundaries, matched evaluation, bounded recovery mechanism and observed failure limits. Pose whether clean gate insertion changes task outcomes and whether offline vulnerability affects physical completion.
- **Evidence:** A–N, with A/B archive caveat.
- **Figures/tables:** F1, F8–F9; T1.
- **Must not claim:** novelty over the literature without a separate review, learned low-level control, or that compatibility proves usefulness/necessity.

## 3. Related Work

### 3.1 Vision-language planning and skill authorization

- **Claims:** position seven-class progress authorization relative to structured planning and general VLM/VLA policies; specify the distinction rather than asserting a ranking.
- **Evidence:** implementation plus I–N; external primary-source literature review remains to be done.
- **Figures/tables:** T1 for this system's roles, not an unsupported competitor comparison.
- **Must not claim:** state of the art or general language reasoning.

### 3.2 Bimanual verification, recovery and learned motor policies

- **Claims:** distinguish observation-based failure detection, bounded predefined corrections, proprioceptive readiness and intervention efficacy; discuss ACT as a policy family without treating the local implementation as representative performance.
- **Evidence:** A–H, P; external citations to be selected later.
- **Figures/tables:** F4–F5, T2–T3.
- **Must not claim:** comprehensive literature coverage, superiority over ACT or formal safety guarantees from these results.

## 4. Method

### 4.1 Observation and authority boundaries

- **Claims:** RGB and command feed the learned gate; calibrated RGB and robot joints/action history feed the controller; object poses/contacts belong to an independent scoring path.
- **Evidence:** gate/controller/evaluator sources, M/N isolation audits.
- **Figures/tables:** F1, T1.
- **Must not claim:** privileged contact feedback to runtime recovery or an end-to-end learned controller.

### 4.2 Validated graph and registered parallel execution

- **Claims:** rule-based bounded instruction parsing, dependency/resource validation, nodes 1 and 7 in parallel, both-arm handoff reservation, six authorization boundaries for seven symbolic nodes.
- **Evidence:** `planner.py`, `full_task.py`, Phase-4 protocol and traces.
- **Figures/tables:** F2; T1.
- **Must not claim:** arbitrary DAG execution, a learned graph generator or a measured parallelism speedup without a sequential comparison.

### 4.3 Learned progress gate and frozen acceptance rule

- **Claims:** ResNet18 + mean-pooled learned token embeddings + fusion classifier; train-only class weights; expected or latest-completed phase accepts, WAIT/other phase rejects. No confidence threshold/retry loop.
- **Evidence:** I/J and training protocol; M/N production semantics.
- **Figures/tables:** F1, F8 acceptance routes; T1.
- **Must not claim:** exact next-skill classification from completed-phase acceptance, continuous gate control or open-vocabulary compositional understanding.

### 4.4 Verification and bounded adaptive recovery

- **Claims:** camera-visible goal checks select feasible registered correction candidates by declared cost; finite retries and fail-closed stops; independent evaluator certifies physical success.
- **Evidence:** A–B, supervisor/controller implementation; no persistent memory in Phase 4/5.
- **Figures/tables:** F1, F4; T1–T2.
- **Must not claim:** learned recovery motions, calibrated optimal costs or measured persistent-memory benefit.

## 5. Experimental Setup

### 5.1 Task, scene, physical scoring and populations

- **Claims:** two simulated arms, primitive objects/fiducials, explicit nominal jitter and severity scaling; success includes contact provenance and stable release, not only placement.
- **Evidence:** A–H protocols and M/N nominal protocols; split/source manifests.
- **Figures/tables:** F3, T3; statistical-audit population table in supplement.
- **Must not claim:** all studies share identical seeds, scene constructors, controller revisions or distributions.

### 5.2 Training, integrity and held-out data

- **Claims:** original 20/5/4 represented trajectories; disclose global-label contamination of historical prototype and its correction; five validation-selected models; 25 fresh source attempts, 24 successful trajectories retained for VLA evaluation.
- **Evidence:** I–K and original/fresh image audits.
- **Figures/tables:** F6, T4.
- **Must not claim:** 25 evaluated VLA trajectories, five original test trajectories, random independent frames or that test-label contamination was absent historically.

### 5.3 Frozen evaluations and statistical plan

- **Claims:** identify development, retrospective audit and preregistered confirmation separately; Wilson per-variant intervals, exact paired McNemar, ten-test Holm family in Phase 4 and two-test family in Phase 5; model SD is not an environment CI.
- **Evidence:** H, J–N protocols and [statistical audit](paper-statistical-audit.md).
- **Figures/tables:** T2–T5; avoid repeating all plot values in prose.
- **Must not claim:** global seed freshness for reused historical identifiers or equivalence from p = 1.

## 6. Results

### 6.1 Recovery benefit and perturbation limits

- **Claims:** matched local recovery benefit and candidate dependence, explicitly conditional on archival; committed severity degradation and dominant failures.
- **Evidence:** A–D; keep old 10-seed and historical 50-case studies separate.
- **Figures/tables:** F4; T2–T3 hold exact counts/CIs and provenance, figure emphasizes paired changes and failure landscape.
- **Must not claim:** general physical robustness, or selector superiority over cautious-only from a nonsignificant comparison.

### 6.2 VLA reproducibility, fresh performance and offline shifts

- **Claims:** model-seed stability on the known test; imperfect fresh performance; heterogeneous contrast/language sensitivity despite nearly identical clean scores.
- **Evidence:** I–L; five models sharing 24 fresh source trajectories.
- **Figures/tables:** F6–F7; T4 retains numerical denominators and metrics.
- **Must not claim:** record accuracy is task success or offline OOD is closed-loop physical testing.

### 6.3 Clean closed-loop compatibility

- **Claims:** 350 episodes on 50 matched environments; 47/50 in all seven variants; identical physical trajectories, no observed rejections; handoff failures 9004/9007/9043.
- **Evidence:** M raw episodes, paired analysis, final audit.
- **Figures/tables:** F8; T5.
- **Must not claim:** 250 independent learned-model environments, equivalence, or improvement over ungated control.

### 6.4 Contrast translates into system-level failure

- **Claims:** one prespecified model, 120 episodes/30 environments; clean and moderate 29/30, strong 0/30; illegal phase-2 prediction at phase 4; gate-only image intervention verified.
- **Evidence:** N and original Phase-3B contrast definitions.
- **Figures/tables:** F9; T5.
- **Must not claim:** all models fail identically under closed-loop contrast, strong runs have fewer physical failures because control improved, or 30 additional failures.

### 6.5 Optional deployment note

- **Claims:** historical OpenVINO component timings on recorded Intel devices, with IR identity and timing scope disclosed.
- **Evidence:** O; optional T6 or supplementary table.
- **Must not claim:** corrected-model hardware benchmark, clean sampled generalization, simulated-task throughput or real-robot evidence.

## 7. Analysis / Ablations

### 7.1 Fork, visibility and handoff mechanisms

- **Claims:** visibility diagnostic and fork orientation intervention have limited/negative results; segment-level retention evidence supports specific historical failure descriptions; readiness predicts but does not guarantee retention.
- **Evidence:** D–G.
- **Figures/tables:** F4–F5; T3 and mechanism supplement.
- **Must not claim:** exact coordinates cure perception, every handoff failure has the same cause, or endpoint-only Phase-4/5 records identify dynamics.

### 7.2 Development versus failed dwell confirmation

- **Claims:** show development improvement alongside primary confirmatory p = 0.1796875 and two lost baseline certifications; fewer inserted holds are not equivalent efficacy or total-runtime savings.
- **Evidence:** H, with correct 93 reached-handoff and 100 full-task denominators.
- **Figures/tables:** F5; a supplementary dwell-results table drawn from the evidence matrix (T2 is reserved for recovery/candidate registries).
- **Must not claim:** successful efficacy confirmation or a proven cure.

### 7.3 Failed motor-policy baseline and attribution limits

- **Claims:** full-table ACT smoke attempts fail despite low offline MAE; separate nominal mug-only success; deterministic motor execution is an architectural choice, not a demonstrated universal superiority result.
- **Evidence:** P, archive status explicit.
- **Figures/tables:** T1 roles; supplementary development table rather than an inflated main comparative bar plot.
- **Must not claim:** matched statistical superiority over ACT or all learned manipulation failing.

## 8. Limitations

- **Claims:** enumerate the ranked [reviewer risks](paper-reviewer-risk-audit.md): single simulated task, deterministic motor controller, task-specific gate, source conditioning, bounded diversity, weak full-task learned baseline, unresolved handoff, one-checkpoint Phase 5, legacy hardware evidence and archival gaps.
- **Evidence:** all negative/qualified findings A–P.
- **Figures/tables:** refer to F5, F7, F9 and T1; do not bury failures only in supplement.
- **Must not claim:** limitations are solved by five training seeds, clean matching, Intel execution or more nominal demonstrations.

## 9. Conclusion

- **Claims:** constrained gate integration is clean-compatible in this declared simulation setting; verification/recovery and independent physical scoring expose failures; strong contrast can terminate otherwise successful execution.
- **Evidence:** M/N for headline synthesis, A/H for recovery benefit and limits with archival qualification.
- **Figures/tables:** no new evidence or new numerical aggregation.
- **Must not claim:** readiness for unrestricted deployment, a new motor policy, or future experiments already performed.

## Writing readiness

Start the bounded draft now. No additional experiment is necessary before writing. Durable packaging of existing local-only results and a scoped primary-source literature review remain pre-submission tasks requiring separate follow-up; nothing in this outline starts them automatically.
