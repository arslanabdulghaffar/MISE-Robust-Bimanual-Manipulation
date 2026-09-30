# Independent pre-submission review: scientific revision decision memo

**Planning complete; revisions/analyses/experiments are not represented as executed.** Baseline `197c9683b9524186e460f618b81f9af82d739288`; 2026-09-30. Frozen manuscript, visual PDF, code, protocols and result artifacts remain unchanged.

## Authority and interpretation

The [complete authoritative review](independent-review-authoritative-items.md) is archived verbatim, with original attachment SHA-256 `d55b47bd665d762861249d706980d5ed60f77e418b59f76648c5b9070c703dc4`. The thirty sections below reproduce each actual reviewer concern and every requested revision without merging, renaming or softening them. A concern without a separate “Required revision” heading is preserved in full; no new requirement is attributed to the reviewer.

Responses are explicitly separate assessments, not replacements for reviewer wording. “Existing evidence resolves it” addresses scientific/factual support, not completion of a future manuscript or publication asset. “No new experiment” does not mean no work: saved-data uncertainty analysis, figure assembly, bibliography review and reviewer access are distinct outstanding actions. P1 is scientific validity/evidence needed before a revised submission; P2 is publication presentation/access integration. All three experimental designs remain `DRAFT_NOT_EXECUTION_READY` and `execution_authorized: false`.

## Decisions and minimum high-value work

1. Adopt the W1 monitoring objective: valid continuation versus invalid continuation, with false-veto costs. Preserve the allowed negative-paper alternative; neither favorable learning results nor publishability is promised.
2. Prioritize A, subject to physically reproducible interventions, independent labels and a validated matched-state harness. It directly addresses W1/W8 and the physical-state portion of W9. Do not run its uncommissioned draft.
3. Recommend B as targeted replication across all five frozen checkpoints. It addresses W9's model-seed limitation, not useful veto.
4. Defer C's duplicate comparison. Current cost-ranked and fixed-direct-first policies are structurally equivalent. W7 requires an empirical same-registry ranking comparison and suggests fixed and state-aware controls. Two distinct fixed orders could test isolated order sensitivity, but **would not establish adaptive-ranking value**. Seek an author decision on that narrower study, withdrawing ranking-value claims, or justifying/freezing a genuinely different state-aware selector. No comparison is completed by this plan.
5. Schedule A3's validated saved-data uncertainty analysis separately; it requires no new robot episodes by itself. Keep original statistics immutable.
6. Do not expand into broad ACT benchmarking, factor-isolation robustness, a new language encoder or edge deployment merely to broaden the paper. Those studies become necessary only for claims not adopted here. W8's cue dependence remains unmeasured; no A/B result should be presented as isolating it.
7. Implement no manuscript/figure changes now. The future argument is progress estimation → constrained authorization → physical evaluation → observed agreement and failure boundaries. Retain the frozen title and contribution bullets pending an explicitly authorized manuscript revision.

| Candidate | Recommendation | Planning estimate before any execution |
| --- | --- | --- |
| A — useful veto | Highest priority after author-approved design/commissioning | At most 50 source runs plus 200 continuations: about 48 min full-episode-equivalent proxy; reserve 1–3 h simulation. Ten new modality-ablation fits: 28–52 min full-model proxy; reserve 1–2 GPU-h on comparable H100 MIG hardware. |
| B — five-checkpoint contrast | Approve only after protocol/implementation checks; not a substitute for A | 480 episodes on 30 matched environments: 92–109 min historical-host proxy; reserve 2–3 h with a comparable CUDA device and CPU rendering. No retraining. |
| C — same-registry selection | Defer duplicate design; optional two-fixed-order study only after accepting its narrower question | Optional 200 episodes: about 38 min proxy; reserve 60–90 min CPU simulation; no GPU/model fitting. A new state-aware policy needs its own design and refreshed cost estimate. |

Resource estimates use retained timings, not new measurements, and exclude implementation, commissioning, author review and machine contention. GPU and simulation allowances are different resource scopes, not guaranteed additive wall time. Present device availability and minimum memory are not established. No resource estimate authorizes execution.

## Evidence package

| Output | Purpose |
| --- | --- |
| [Scientific framing](reviewer-revision-scientific-framing.md) | Veto-only causal argument, research objective and claim repair |
| [Label/boundary semantics](vla-label-and-boundary-semantics.md) | Labels, chronology, actual transition-source inventory, six-call runtime input and scene cues |
| [Readiness/dwell reconciliation](readiness-dwell-provenance-reconciliation.md) | Cohorts, decisions, endpoints and retained anomalies |
| [Closest-work comparison](closest-work-comparison.md) | Twelve-column comparison of learned authority, monitoring, constraints, recovery and evaluation |
| [Master index](master-experiment-index.md) / [JSON](../../artifacts/research/master_experiment_index.json) | 31 studies; 110 frozen source records; version/population/endpoint distinction |
| [Reproducibility audit](reproducibility-gap-audit.md) | 65 specification/gap checks with source bindings |
| [Statistical revision plan](statistical-revision-plan.md) | Proposed saved-data uncertainty and matched-effect analyses |
| [Figure/editorial plan](reviewer-figure-revision-plan.md) | F1–F10 actions, including unresolved exact editorial allegations |
| [Protocol A](../../eval/research/useful_veto_protocol_draft.yaml) | Actual valid/invalid states and trained modality controls |
| [Protocol B](../../eval/research/vla_five_checkpoint_contrast_protocol_draft.yaml) | Complete five-checkpoint contrast replication |
| [Protocol C](../../eval/research/recovery_ranking_protocol_draft.yaml) | Same-registry selection, duplicate-policy limitation and absent state-aware comparator |

## Thirty issue-by-issue responses

### W1

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W1:start -->
> W1. THE CENTRAL UNRESOLVED QUESTION IS WHAT USEFUL CAPABILITY THE
> LEARNED GATE ADDS
> ============================================================
>
> This concern is deeper than the observation that clean success does not
> improve.
>
> Under the matched deterministic execution described in the paper, the gate
> can either authorize the same next action that the ungated executor would
> perform or permanently stop further execution.
>
> Consequently, assuming the gate does not otherwise change physical timing or
> trajectories:
>
>     A completed gated success must also be an ungated success.
>
> In other words, this veto-only architecture cannot create additional completed
> tasks relative to the unchanged executor. It can preserve completion or
> prevent it.
>
> This is a deduction from the described architecture, not an additional
> experimental finding.
>
> The paper should therefore not organize the scientific value of the gate
> around an improvement in completion rate that this architecture does not
> enable. Its potential value would instead lie in identifying genuinely
> inappropriate continuation, avoiding unnecessary execution, or providing
> useful abstention.
>
> The present evidence demonstrates unnecessary stopping under strong contrast,
> but does not demonstrate beneficial stopping when the physical or semantic
> state actually makes continuation inappropriate.
>
> Required revision:
> Choose a clear scientific objective.
>
> One option is to evaluate the gate as a monitor, measuring both correct
> rejection of invalid states and incorrect rejection of valid states.
>
> Another option is to retain an explicitly negative systems-analysis paper,
> but establish a sufficiently novel and transferable lesson about evaluation
> or failure mechanisms.
>
> A positive gate result is not mandatory for publication. A clear, substantive
> scientific payoff is.
<!-- reviewer-verbatim:W1:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** No: clean compatibility and contrast-induced stopping establish no beneficial veto. The conditional architectural deduction is supported by [framing](reviewer-revision-scientific-framing.md) and the unchanged controller/runner; it is not a new measured effect.
- **Manuscript clarification sufficient?:** No for a positive monitor-utility claim. Reframing alone is sufficient only to withdraw that claim; the alternative negative-paper route still needs a substantive, transferable payoff and closest-work argument.
- **New experiment genuinely required?:** Yes for demonstrated useful monitoring: A. A positive outcome is not mandatory. No experiment is logically necessary to state the veto-only deduction or adopt an explicitly bounded negative analysis.
- **Proposed exact action:** Organize the question around correct invalid-state rejection and false veto of valid states; prioritize A after commissioning. Preserve the review's negative-paper alternative and assess its payoff against W2. Never optimize experiments or reporting toward a favorable conclusion.
- **Priority:** P1 — central scientific objective and highest-value follow-up.
- **Expected impact on scientific claim:** Nominal completion improvement is not an available causal benefit under unchanged deterministic execution; monitor utility remains an empirical open question.

### W2

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W2:start -->
> W2. NOVELTY IS ASSERTED MORE CLEARLY THAN IT IS ESTABLISHED
> ============================================================
>
> The proposed novelty consists primarily of audited integration and separation
> of classification, authorization, and physical completion.
>
> This is coherent, but the supplied files do not contain the actual related-work
> analysis needed to establish how this differs from the closest existing
> systems. The dossier refers to a 24-reference bibliography elsewhere; that
> bibliography is not presented here.
>
> I therefore cannot conclude that the approach is already known. Equally, I
> cannot verify the claimed distinctiveness from the supplied materials.
>
> Required revision:
> Provide a focused comparison with the closest work on hybrid execution,
> task-progress monitoring, constrained authorization, verification, and
> recovery.
>
> The comparison should identify differences in learned authority, available
> inputs, feedback, task scope, failure interventions, and physical evaluation—
> not merely compare headline success percentages.
>
> The main contribution should answer:
> "What can another researcher now understand, measure, or implement that was
> not adequately established before?"
>
> Transparency and careful auditing strengthen credibility, but they do not
> substitute for this answer.
<!-- reviewer-verbatim:W2:end -->

Response:

- **Assessment:** Agree that distinctiveness was not established by the supplied dossier; neither novelty nor prior duplication follows from missing materials.
- **Existing evidence resolves it?:** Partly: the [closest-work table](closest-work-comparison.md), [verified literature matrix](literature-review-matrix.md), [actual Related Work](../../paper/mise-manuscript-v0.4.md#2-related-work) and [reference audit](../../paper/reference-audit-v0.4.md) are now linked. A comparison is not proof of priority or sufficient novelty.
- **Manuscript clarification sufficient?:** Yes for providing and integrating the missing comparison; no purely rhetorical correction can establish an otherwise absent scientific payoff.
- **New experiment genuinely required?:** Not inherently for literature comparison. A is needed if useful invalid-state discrimination becomes the contribution; a negative systems paper instead needs a well-supported transferable measurement lesson.
- **Proposed exact action:** Use the twelve-column comparison to distinguish authority, inputs, feedback, constraints, recovery and outcome evaluation. State the implementable acceptance contract and isolated failure-propagation measurement; explicitly acknowledge established monitoring/hybrid precedents and do not claim firstness.
- **Priority:** P1 — contribution/related-work positioning.
- **Expected impact on scientific claim:** Restricts novelty to an inspectable, task-scoped evaluation contribution unless further evidence supports a stronger capability.

### W3

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W3:start -->
> W3. PROGRESS CLASSIFICATION AND NEXT-ACTION PREDICTION NEED A MORE
> PRECISE FORMAL DEFINITION
> ============================================================
>
> The model predicts 1,1,2,3,5,5 at boundaries where the registered eligible
> phases are 1,2,3,4,5,6. Four decisions are accepted because the prediction
> matches the latest completed phase.
>
> This may be entirely reasonable for a visual progress recognizer. However,
> the method must define whether a training label denotes the currently visible
> state, the active controller phase, the last completed phase, or the next
> action.
>
> Otherwise, the same prediction can appear correct under one interpretation
> and incorrect under another.
>
> Required revision:
> Define the labeling function and boundary timing mathematically.
> Show representative labeled images around each transition.
> Explain when the two-route acceptance rule was fixed relative to model
> development and evaluation.
>
> Do not interpret completed-phase acceptance as evidence that the network
> independently selected the next skill.
<!-- reviewer-verbatim:W3:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Partly: [exact semantics](vla-label-and-boundary-semantics.md) identifies active-controller-phase labels and pre-action observation timing, separates them from physical certification, and records rule history. Actual labeled transition-source inventory and publication-plate status are distinguished from seed9001 evaluation frames.
- **Manuscript clarification sufficient?:** Definitions, chronology and interpretation can be clarified from retained code/history. An actual labeled transition plate still needs assembly from saved records; the hypothetical labels in the clean boundary table are not a substitute.
- **New experiment genuinely required?:** No new experiment is inherently required. Saved-image/record selection, provenance verification and figure assembly are publication work; unavailable historical ordering must remain unknown.
- **Proposed exact action:** Publish the mathematical label/acceptance functions, source observation timing, annotated saved transition examples and exact rule chronology. The two-route rule appears with initial VLA integration in d4a6ee2; this does not establish pre-initial-model preregistration. Keep four completed-progress acceptances separate from correct next-skill predictions.
- **Priority:** P1 — method validity; transition plate pending.
- **Expected impact on scientific claim:** Prevents reinterpretation of scheduler-supported acceptance as independent network skill selection.

### W4

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W4:start -->
> W4. THE RUNTIME LANGUAGE INPUT IS INSUFFICIENTLY EXPLICIT
> ============================================================
>
> The manuscript should show the exact text supplied at each of the six gate
> calls.
>
> Is it the complete user instruction throughout the episode, or a phase-specific
> command provided by the deterministic scheduler?
>
> A scheduler-provided command can indirectly convey phase context, even when
> the network has no explicit DAG input. That would not automatically invalidate
> the method, but it changes the interpretation of what the model infers from
> vision and language.
>
> Also, incompatible-command examples labeled WAIT test command compatibility.
> They do not necessarily test recognition of a physical failure or a genuinely
> blocked manipulation state.
>
> Required revision:
> Provide the runtime command sequence, command-generation procedure, and exact
> semantics of WAIT/BLOCKED.
<!-- reviewer-verbatim:W4:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes for the factual ambiguity: [semantics](vla-label-and-boundary-semantics.md) verifies all 1,500 learned Phase4 calls use exactly `Set the table.`; code supplies the literal full instruction, not phase commands.
- **Manuscript clarification sufficient?:** Yes: integrate the six-call text/RGB table and the training/runtime distinction.
- **New experiment genuinely required?:** No. Existing code and saved decision logs suffice.
- **Proposed exact action:** Show all six calls with command, native RGB source, eligible phase, prediction and route. Explain training class0 as sampled incompatible-command supervision; runtime0 rejects authorization rather than waiting/retrying or diagnosing physical failure.
- **Priority:** P1 — method/input transparency.
- **Expected impact on scientific claim:** Removes scheduler-text phase leakage as an explanation for this recorded runtime while preserving the narrow command-compatibility claim.

### W5

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W5:start -->
> W5. THE LANGUAGE ENCODER HAS A STRUCTURAL LIMITATION
> ============================================================
>
> With the described mean-pooled token embeddings and no positional encoding,
> commands containing the same token multiset receive the same pooled text
> representation.
>
> For example:
> "place the spoon left of the fork"
> and
> "place the fork left of the spoon"
>
> cannot be distinguished by this text representation alone.
>
> This is an architectural deduction, not an observed failure in the reported
> experiments.
>
> The existing bounded-command framing is appropriate. Broader relational or
> compositional language claims would require a different encoder and
> corresponding evaluation.
<!-- reviewer-verbatim:W5:end -->

Response:

- **Assessment:** Agree; this is a structural deduction, not an observed benchmark failure.
- **Existing evidence resolves it?:** Yes: [text-encoder inspection](vla-label-and-boundary-semantics.md) establishes masked mean pooling without positional encoding, with truncation/UNK qualifications.
- **Manuscript clarification sufficient?:** Yes for the bounded-command paper. The stated relational examples preserve the token multiset and cannot be distinguished by that text representation alone.
- **New experiment genuinely required?:** No for documenting this limit. A different encoder and corresponding evaluation would be needed only for broader relational/compositional claims, outside this plan.
- **Proposed exact action:** Retain the review's example and state order invariance for retained token multisets. Remove any general compositional-language implication; do not invent a measured failure rate or change the frozen model.
- **Priority:** P1 — claim boundary.
- **Expected impact on scientific claim:** Limits language competence to the evaluated task-specific catalog and preprocessing.

### W6

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W6:start -->
> W6. THE GRAPH MECHANISM SHOULD REMAIN EXPLICITLY SCHEDULE-SPECIFIC
> ============================================================
>
> The use of max(completed IDs 1...6) as the latest completed phase works with
> the registered monotonically ordered execution schedule.
>
> It does not automatically generalize to arbitrary DAG execution, where
> numerical node order need not match completion order.
>
> Similarly, the six gate calls for seven symbolic nodes should remain explicit:
> mug node 7 is handled within the initial parallel group, not by an
> independently evaluated learned decision.
>
> This is a scope limitation, not necessarily an implementation error.
<!-- reviewer-verbatim:W6:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes: [schedule semantics](vla-label-and-boundary-semantics.md) traces `max(completed ∩ {1,…,6})`, seven symbolic nodes, six phases and no independent gate for node7.
- **Manuscript clarification sufficient?:** Yes: Methods, Limitations and aligned graph/schedule caption must state this scope.
- **New experiment genuinely required?:** No for the present registered schedule; arbitrary-DAG claims would require a different mechanism and evaluation.
- **Proposed exact action:** Show prerequisite graph separately from registered order, exclude node7 from the completed maximum, and qualify six calls by all boundaries being reached.
- **Priority:** P1 — structural scope; F2 implements presentation.
- **Expected impact on scientific claim:** Prevents a schedule-specific numeric summary from being presented as a general DAG progress operator.

### W7

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W7:start -->
> W7. THE STRONGEST RECOVERY RESULT DOES NOT ESTABLISH THE VALUE OF THE
> LEARNED GATE OR ISOLATE ADAPTIVE RANKING
> ============================================================
>
> The increase from 15/100 to 96/100 is substantial within the historical
> matched block. However, it is a result for deterministic recovery, not a
> contribution attributable to learned progress gating.
>
> Furthermore, the direct-only and cautious-only conditions replace the entire
> recovery registry, including removal of the fork correction.
>
> Thus, the ablation changes which corrective actions are available, not only
> how the supervisor ranks them.
>
> Required revision:
> Compare ranking strategies with the same complete registry, camera-derived
> parameters, attempt budget, and episode budget.
> Useful controls include a fixed ordering and a state-aware ordering.
>
> Keep the existing registry-restriction experiment, but describe it as such.
> The 96/100 versus 93/100 comparison does not establish superiority over the
> cautious-only configuration.
<!-- reviewer-verbatim:W7:end -->

Response:

- **Assessment:** Agree with both attribution and confounding concerns; the requested empirical same-registry ranking comparison remains unmet. State-aware ordering is a suggested useful control, not a specifically mandated algorithm.
- **Existing evidence resolves it?:** Partly: [recovery audit](paper-recovery-evidence-audit.md), [reproducibility audit](reproducibility-gap-audit.md) and [C draft](../../eval/research/recovery_ranking_protocol_draft.yaml) show registry replacement and fixed default ranking. Existing 96/100 versus 93/100 has paired p=0.25; no superiority is established.
- **Manuscript clarification sufficient?:** Yes to correct deterministic-recovery attribution and withdraw unsupported ranking claims. No to supply the requested empirical same-registry comparison; acceptance of a narrower claim-only response is an author/reviewer decision, not assumed here.
- **New experiment genuinely required?:** Yes for the requested empirical same-registry ranking comparison. Do not run current-default versus fixed-direct-first as independent arms: they are equivalent after identical filtering. Optional two-fixed-order C could test isolated order sensitivity, but a genuinely state-aware comparison would be needed for an adaptive-ranking-value claim.
- **Proposed exact action:** Keep the registry-restriction evidence labeled as such. Defer the duplicate design; seek an explicit author choice among narrower recovery-availability scope, the two-order study, and a separately justified frozen state-aware policy/comparison. Preserve W7 as partially addressed until an accepted scope revision or suitable empirical comparison, not resolved by this draft.
- **Priority:** P1 — claim correction; C execution deferred pending scope.
- **Expected impact on scientific claim:** 15→96 supports availability/use of deterministic corrections, not learned gating or adaptive-ranking superiority.

### W8

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W8:start -->
> W8. THE CLASSIFIER'S INDEPENDENT TEST COVERAGE REMAINS NARROW
> ============================================================
>
> The original test set contains four represented trajectories.
> The fresh holdout improves this to 24 represented trajectories, but all
> represented sources are conditioned on successful physical source verification.
>
> This is particularly important for a gate intended to identify when execution
> should not continue: unsuccessful and abnormal states are not adequately
> characterized by a dataset of successful trajectories.
>
> Exact image-hash separation establishes absence of exact duplication. It does
> not establish diversity of task structure or absence of simpler phase cues.
>
> Required revision:
> Add a held-out set of genuinely failed or blocked states, together with valid
> states that should still be accepted. Evaluate at actual authorization
> boundaries, not only over all sampled frames.
>
> Include image-only and text-only models, plus a simple deterministic or
> schedule-based monitoring control where applicable.
>
> Clarify what the conspicuous scene colors and markers represent, whether they
> occur in model inputs, and whether phase recognition depends on them. Their
> presence alone is not evidence of leakage.
<!-- reviewer-verbatim:W8:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** No for failed/blocked-state coverage or cue dependence. [Semantics](vla-label-and-boundary-semantics.md) and [A design](../../eval/research/useful_veto_protocol_draft.yaml) disclose four original/24 fresh success-conditioned sources, actual-state prerequisites, trained modality ablations and visible fiducials.
- **Manuscript clarification sufficient?:** No for the requested held-out boundary study. Text can clarify sample selection, marker exposure and unmeasured dependence without claiming the empirical gap closed.
- **New experiment genuinely required?:** Yes: A requires actual-state generation/evaluation and properly trained image-only/text-only fits. A/B do not isolate dependence on colors/markers; quantifying that would require a separately frozen cue intervention, not a claim inferred from marker presence.
- **Proposed exact action:** Commission valid and invalid boundary states with independent labels, keep failed/unreached attempts, compare all five frozen models and trained modality/schedule/applicable deterministic controls. Describe marker roles and input exposure exactly. Report cue dependence as unmeasured; a targeted cue study remains a separate unresolved question, not secretly added to A.
- **Priority:** P1 — central missing empirical coverage.
- **Expected impact on scientific claim:** Distinguishes phase recognition on successful sources from useful monitoring; neither exact hash separation nor conspicuous colors prove broad diversity or leakage.

### W9

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W9:start -->
> W9. CLOSED-LOOP ROBUSTNESS IS DEMONSTRATED FOR ONLY ONE CHECKPOINT
> ============================================================
>
> The offline strong-contrast results vary substantially across model seeds, but
> the closed-loop contrast experiment uses model 2026 only.
>
> An especially interesting detail is that this model has 80.377% offline
> strong-contrast accuracy—the upper end of the reported model range—yet obtains
> 0/30 closed-loop successes under that intervention.
>
> This is a useful demonstration that aggregate offline accuracy does not
> identify reliability at critical authorization boundaries.
>
> However, it remains a one-checkpoint result.
>
> Required revision:
> Run the targeted clean/moderate/strong contrast comparison for all five frozen
> checkpoints. Report the first rejected boundary, predicted class, legal
> classes, and physical outcome for each seed.
>
> Add at least one complementary intervention involving an actual invalid task
> state, rather than only a corrupted image of an otherwise executable state.
<!-- reviewer-verbatim:W9:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** No for five-checkpoint closed-loop replication. [Statistical audit](paper-statistical-audit.md) verifies model 2026's 80.377% offline strong-contrast accuracy and the separate one-model 0/30 closed-loop result.
- **Manuscript clarification sufficient?:** No. One-checkpoint scope must remain until new evidence exists.
- **New experiment genuinely required?:** Yes: B for all-five clean/moderate/strong matched episodes, and A for complementary genuinely invalid physical states. B alone does not satisfy the second request.
- **Proposed exact action:** Run neither now. Freeze B's complete five-model panel, fresh 30-seed block and 480-episode design after approval; retain first rejection, predicted/eligible/legal classes and independently observed outcomes. Couple the scientific response with A rather than presenting additional image corruption as physical-invalidity evidence.
- **Priority:** P1 — bounded replication after A design feasibility.
- **Expected impact on scientific claim:** Tests training-seed replication of the negative mechanism while retaining the distinction between aggregate offline accuracy and critical-boundary reliability.

### W10

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W10:start -->
> W10. THE LEARNED-POLICY COMPARISON IS NOT AN ADEQUATE BENCHMARK
> ============================================================
>
> The two ACT candidates are each evaluated on the same single smoke environment,
> and the logs do not bind the evaluated checkpoint bytes.
>
> These results cannot support a comparative claim that MISE outperforms ACT or
> contemporary learned manipulation policies.
>
> The paper already acknowledges this, which is appropriate.
>
> A large end-to-end policy benchmark is not automatically required for this
> paper's narrow monitoring claim. More relevant comparisons are alternative
> progress estimators, authorization rules, and deterministic monitors under an
> identical physical controller.
>
> Keep ACT as development history or rebuild it as a properly matched benchmark.
> Do not give it the rhetorical role of a strong baseline.
<!-- reviewer-verbatim:W10:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes for the benchmark limitation: [master index](master-experiment-index.md) records ACT-V1/V2 on the same 63000 environment and missing evaluated-weight bindings. No evidence supports superiority to ACT.
- **Manuscript clarification sufficient?:** Yes if ACT remains development history/supplement and all comparative-performance rhetoric is removed.
- **New experiment genuinely required?:** No broad end-to-end benchmark is required for the narrow monitoring objective. A adds the more relevant trained modality, schedule and applicable deterministic controls; alternative authorization rules remain untested and are not implied by those controls.
- **Proposed exact action:** Demote ACT and retain provenance caveats. Keep the physical controller fixed for monitor comparisons. Explain why the present minimal design tests estimator/monitor utility under the unchanged rule; any future rule-only comparison must be separately frozen and cannot turn counterfactual saved decisions into observed closed-loop outcomes.
- **Priority:** P1 — comparator claim correction; P2 placement.
- **Expected impact on scientific claim:** Focuses comparison on the actual learned authority without using failed development smokes as a strong baseline.

### W11

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:W11:start -->
> W11. PHYSICAL ROBUSTNESS AND HANDOFF FINDINGS NEED BOUNDED
> INTERPRETATION
> ============================================================
>
> The position, mass, and friction envelopes expand together.
> Therefore, the severity study measures a combined operating-envelope boundary,
> not the isolated effect of each parameter.
>
> The visibility fallback result shows that bypassing insufficient visibility
> alone did not rescue complete tasks. It does not show that perception is
> unimportant.
>
> Likewise, the selected handoff traces identify a dominant failure pattern
> within those cases, not a population-wide causal explanation.
>
> Factor-specific experiments are necessary only if the manuscript wants stronger
> causal claims than these bounded conclusions.
<!-- reviewer-verbatim:W11:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes for bounded interpretation: [recovery evidence audit](paper-recovery-evidence-audit.md) and [index](master-experiment-index.md) identify jointly scaled perturbations, per-seed unchanged visibility-fallback outcomes and selected handoff cases.
- **Manuscript clarification sufficient?:** Yes if the manuscript retains exactly those bounded conclusions.
- **New experiment genuinely required?:** Only for stronger factor-specific or population-wide causal claims; no such experiments are recommended in the minimum plan.
- **Proposed exact action:** Describe severity as a joint operating envelope, fallback as a specific no-rescue diagnostic, and handoff traces as selected-case mechanisms. Do not infer perception irrelevance or a universal failure cause.
- **Priority:** P1 — causal-scope correction.
- **Expected impact on scientific claim:** Preserves negative diagnostics without turning them into untested causal generalizations.

### A1

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:A1:start -->
> A1. THE PRINCIPAL REPORTED PAIRED-TEST CALCULATIONS ARE CONSISTENT
> ============================================================
>
> Recomputing the exact two-sided McNemar/binomial tests from the reported
> discordant pairs gives:
>
> Comparison                         Gains / losses    Exact p
> Adaptive vs none or blind retry        81 / 0        8.27e-25
> Adaptive vs direct-only                 10 / 0        0.001953125
> Adaptive vs cautious-only                3 / 0        0.25
> Gated dwell vs baseline                  7 / 2        0.1796875
> Strong contrast vs clean                 0 / 29       3.72529e-9
>
> These calculations agree with the reported values. This checks numerical
> consistency, not the authenticity of the underlying logs.
>
> The reported Wilson intervals for the contrast outcomes and readiness
> sensitivity/specificity are also consistent with the stated counts.
<!-- reviewer-verbatim:A1:end -->

Response:

- **Assessment:** Agree; the reviewer explicitly distinguishes arithmetic consistency from log authenticity.
- **Existing evidence resolves it?:** Yes for numerical consistency: [frozen statistical audit](paper-statistical-audit.md) retains the paired counts/tests and Wilson intervals. This phase does not rerun significance calculations or claim independent experimental replication.
- **Manuscript clarification sufficient?:** Yes: preserve the existing values, direction of effects, endpoint populations and exploratory/confirmatory qualifications.
- **New experiment genuinely required?:** No; neither new episodes nor a new test is required merely to retain verified arithmetic.
- **Proposed exact action:** Retain all quoted paired comparisons, including adaptive/cautious p=0.25 and dwell p=0.1796875. Link raw records and manifests through R2/R3; do not label the review's arithmetic check proof that historical logs are authentic.
- **Priority:** P1 — statistical interpretation; no numerical repair identified.
- **Expected impact on scientific claim:** Supports consistency of reported calculations, not unqualified efficacy or data authenticity.

### A2

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:A2:start -->
> A2. THERE IS AN UNRESOLVED MAPPING BETWEEN READINESS COUNTS AND
> INTERVENTION COUNTS
> ============================================================
>
> The readiness confirmation table reports:
>
>     TP = 56, FP = 0, TN = 27, FN = 10.
>
> This implies 66 certified positive cases among 93 reached episodes:
>
>     TP + FN = 56 + 10 = 66.
>
> The fresh dwell comparison reports baseline certification of 68/93.
>
> These may describe different runs, revisions, or endpoint definitions.
> They are not necessarily contradictory. However, the supplied presentation
> does not make the mapping sufficiently explicit.
>
> A related clarification concerns 37 predicted-not-secure cases from the
> confusion matrix versus 33 gated dwell insertions.
>
> Required revision:
> Identify the exact seed populations, controller revisions, labels, and decision
> rules behind these quantities. If they refer to the same baseline outcomes,
> reconcile or correct them. If they refer to different experiments, make that
> distinction visible in the table and caption.
>
> This is particularly important because traceability is a central claimed
> contribution.
<!-- reviewer-verbatim:A2:end -->

Response:

- **Assessment:** Agree that the supplied presentation left the mapping unresolved; the evidence now explains the different populations.
- **Existing evidence resolves it?:** Yes for the apparent count mismatch: [reconciliation](readiness-dwell-provenance-reconciliation.md) binds readiness 5001–5100 versus dwell 7001–7100, thresholds, endpoints and source history. Baseline dwell readiness is not logged; 33 comes from intervention-arm initial readings.
- **Manuscript clarification sufficient?:** Yes for cohort/caption clarification. Missing run HEADs and the readiness raw `development_only:true` flag must still be disclosed, not fabricated or rewritten.
- **New experiment genuinely required?:** No. Existing records explain66 versus 68 and37 versus 33.
- **Proposed exact action:** Use explicit READY-CONF/DWELL-CONF study labels and denominators; preserve both numbers and differing reach definitions. Show compatible source hashes separately from unknown execution HEADs and record the genuine metadata anomaly.
- **Priority:** P1 — evidence reconciliation; F5 presentation.
- **Expected impact on scientific claim:** Resolves the cross-study mapping without disguising retained provenance limitations or inventing a baseline confusion matrix.

### A3

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:A3:start -->
> A3. UNCERTAINTY SHOULD FOLLOW THE CORRECT EXPERIMENTAL UNIT
> ============================================================
>
> The 97.333% +/- 0.013 percentage-point result summarizes variation across five
> fitted models. It is not a confidence interval over new trajectories or
> environments.
>
> Add trajectory-level uncertainty for offline evaluation and paired effect
> intervals for matched intervention comparisons.
>
> Do not treat the 350 clean episodes as 350 independently sampled environments,
> or the 1,500 gate calls as independent robot trials.
>
> For perspective, a Wilson interval calculated from 47/50 is approximately
> 83.78% to 97.94%. The point estimate is useful, but the environment-level
> precision remains limited.
<!-- reviewer-verbatim:A3:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Partly: correct units and model-SD interpretation are documented, but the requested trajectory and paired-effect intervals have not been produced. [Statistical plan](statistical-revision-plan.md) is a design, not completion.
- **Manuscript clarification sufficient?:** No for delivering the additional uncertainty estimates; wording alone cannot supply them.
- **New experiment genuinely required?:** No new physical experiment or model inference is inherently needed. A separately authorized, validated saved-data analysis is required, with new versioned outputs and frozen originals retained.
- **Proposed exact action:** Validate the paired-score interval implementation including zero-discordance cases; use trajectory-cluster resampling where supported, preserve all matched model/condition blocks, and distinguish record-weighted/equal-trajectory estimands. Do not fabricate clean per-record errors or use 350 episodes/1,500 calls as independent environments.
- **Priority:** P1 — saved-data analysis before revised numerical submission.
- **Expected impact on scientific claim:** Adds uncertainty at the physical/source unit without mistaking fitted-model variation for environmental precision.

### A4

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:A4:start -->
> A4. PRESERVE THE DISTINCTION BETWEEN FAILED CONFIRMATION AND NO EFFECT
> ============================================================
>
> The dwell experiment did not meet its primary efficacy criterion.
> This does not prove that dwell has no effect. Conversely, the positive point
> estimate does not establish effectiveness.
>
> The paper handles this distinction appropriately. Retain the primary endpoint
> and avoid replacing it with whichever secondary outcome looks most favorable.
<!-- reviewer-verbatim:A4:end -->

Response:

- **Assessment:** Agree and retain the existing distinction.
- **Existing evidence resolves it?:** Yes: [dwell reconciliation](readiness-dwell-provenance-reconciliation.md) and [statistical audit](paper-statistical-audit.md) retain the failed primary handoff criterion and positive point estimate.
- **Manuscript clarification sufficient?:** Yes; this is preservation, not a demand to change the endpoint or obtain a significant result.
- **New experiment genuinely required?:** No. A replication is not required merely because confirmation failed.
- **Proposed exact action:** Keep the primary endpoint and exact paired result; say the criterion was not met, not that the true effect is zero. Do not substitute a favorable secondary full-task endpoint.
- **Priority:** P1 — preserve negative confirmation.
- **Expected impact on scientific claim:** Prevents both a no-effect claim and an unsupported efficacy claim.

### A5

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:A5:start -->
> A5. PRESERVE THE DISTINCTION BETWEEN 30 STOPS AND 29 ADDED FAILURES
> ============================================================
>
> All 30 strong-contrast episodes reject, but one matched environment already
> fails physically in the ungated and clean conditions.
> The intervention therefore creates 29 additional task failures.
>
> The later physical outcomes of stopped episodes are unobserved; they should not
> be assigned successful or failed handoff labels as though those phases had
> actually executed.
<!-- reviewer-verbatim:A5:end -->

Response:

- **Assessment:** Agree and retain the existing distinction.
- **Existing evidence resolves it?:** Yes: [contrast analysis](../../artifacts/research/vla_closed_loop_contrast_analysis.json) and [master index](master-experiment-index.md) distinguish 30 stops from 29 additional matched task failures.
- **Manuscript clarification sufficient?:** Yes; preserve reached-phase and outcome denominators.
- **New experiment genuinely required?:** No for this correction; B is separately needed for W9, not to redefine historical results.
- **Proposed exact action:** Report all 30 rejections, 29 added failures and one shared physical-failure environment. Do not assign contact/retention outcomes to unexecuted suffixes or claim strong contrast prevented physical failure.
- **Priority:** P1 — outcome attribution; F8 presentation.
- **Expected impact on scientific claim:** Keeps gate stopping distinct from observed physical failure and matched outcome loss.

### R1

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:R1:start -->
> R1. A READABLE RESEARCH NARRATIVE IS NOT YET A REPRODUCIBLE METHOD
> ============================================================
>
> The supplied documents explain the system's organization well, but do not give
> a complete reproduction recipe.
>
> The final manuscript and supplement should provide:
>
> Simulation and control:
> Simulator/version, robot and gripper models, simulation time step, control
> frequency, relevant contact settings, calibration procedure, camera-based
> object localization, and actual randomization ranges with units.
>
> Success and failure:
> Exact online and independent scoring thresholds, support/release/stability
> predicates, collision and timeout definitions, and the conditions under which
> an episode is classified as unreached.
>
> Learning:
> Optimizer, learning rate, batch size, training duration, checkpoint selection
> rule, class-weight formula, augmentations, vocabulary, unknown-token handling,
> and initialization.
>
> ImageNet normalization should not be treated as specifying whether the visual
> backbone was pretrained or which layers were fine-tuned.
>
> Recovery:
> The full candidate registry, feasibility tests, parameterization, ranking
> equation, and origin of the declared success estimates.
> Explain the units or normalization used when duration and cost are added in the
> ranking expression.
>
> Readiness:
> The sampling frequency and time span represented by the final ten gripper
> samples. Confirm that the feature is available before the intervention decision
> it is intended to inform.
<!-- reviewer-verbatim:R1:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Partly: [65-item reproducibility audit](reproducibility-gap-audit.md) provides exact code/configuration anchors and statuses. Some historical bindings, candidate-prior calibration and external calibration are missing, not recoverable by narrative.
- **Manuscript clarification sufficient?:** Yes for publishing existing settings and candid gaps. No for inventing unavailable calibration/validation evidence.
- **New experiment genuinely required?:** No to disclose and bound the present recipe. Stronger calibration, validated candidate-probability or hardware claims would require new evidence and are not adopted.
- **Proposed exact action:** Publish the checklist in Methods/supplement: actual scene randomization, online/physical thresholds, contact/dwell/timing rules, complete optimizer/pretraining/fine-tuning recipe, registry/score units and uncalibrated priors. State ten samples span about 0.300 s first-to-last at 30 Hz and are available before intervention.
- **Priority:** P1 — reproducibility specification.
- **Expected impact on scientific claim:** Turns high-level description into an inspectable bounded recipe while keeping incomplete validation visible.

### R2

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:R2:start -->
> R2. DIFFERENT EXPERIMENTAL REVISIONS NEED A MASTER MAPPING
> ============================================================
>
> The recovery, severity, handoff, classifier, clean closed-loop, contrast, and
> hardware studies do not all share the same population, controller revision, or
> model provenance.
>
> Provide one experiment-index table containing:
> study ID, seed set, software revision, checkpoint hash, outcome definition,
> protocol-freeze date, and available artifacts.
>
> This would prevent readers from treating 96/100, 91/100, and 47/50 as
> interchangeable estimates of a single unchanged configuration.
<!-- reviewer-verbatim:R2:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes at the planning-package level: [master index](master-experiment-index.md) and [JSON](../../artifacts/research/master_experiment_index.json) map 31 studies and 110 frozen sources with populations, endpoints, hashes and chronology.
- **Manuscript clarification sufficient?:** Yes: integrate a readable study table/supplement with the same identifiers; unavailable historical execution revisions remain explicitly unknown.
- **New experiment genuinely required?:** No.
- **Proposed exact action:** Use the index rather than pooling 96/100, 91/100, 47/50 or 29/30. Preserve the distinction between an actual local training HEAD, recorded remote-at-start HEAD, matching source blob, protocol freeze and archive commit.
- **Priority:** P1 — provenance consolidation.
- **Expected impact on scientific claim:** Prevents cross-study/version numbers from masquerading as one configuration's repeated estimate.

### R3

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:R3:start -->
> R3. REPORTED AUDITS SHOULD BE EXTERNALLY INSPECTABLE
> ============================================================
>
> The words "frozen," "audited," and "preregistered" should be linked to
> inspectable manifests, configurations, timestamps, and artifacts.
>
> Separate historical exploratory studies from later frozen confirmations.
> The retrospective organizing hypothesis should not be presented as a globally
> preregistered hypothesis.
>
> Where artifacts are unavailable, state exactly which claim cannot be
> independently reproduced.
> Do not imply that archiving summary numbers repairs missing evaluated checkpoint
> bindings.
>
> Keep the unsupported development readiness AUC omitted unless its provenance
> is recovered.
<!-- reviewer-verbatim:R3:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Partly: archived numerical evidence, hashes and [index](master-experiment-index.md) improve traceability. Private relative links do not grant external access, and missing historical evaluated-weight bindings/AUC/source provenance remain missing.
- **Manuscript clarification sufficient?:** No: manuscript disclosure plus an author-approved reviewer-access mechanism is needed. This phase does not change repository visibility or publish private artifacts.
- **New experiment genuinely required?:** No experiment repairs missing historical provenance. An access bundle/permissions decision is publication coordination, not scientific rerunning.
- **Proposed exact action:** Prepare the availability-to-claim map below and request author approval for private reviewer access or a scoped immutable bundle. Link freezes/manifests and label retrospective hypotheses/exploratory studies accurately. Keep unsupported AUC omitted and ACT checkpoint binding explicitly unreproducible.
- **Priority:** P1 — inspectability before submission; external release requires approval.
- **Expected impact on scientific claim:** Supports auditability without pretending summaries reconstruct unavailable historical execution.

### R4

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:R4:start -->
> R4. RUNTIME EVIDENCE SHOULD REMAIN SECONDARY UNLESS UPDATED
> ============================================================
>
> The current prediction timing includes preprocessing but excludes rendering and
> model loading. The Intel/OpenVINO measurements use a different, legacy
> classifier and a prepared-input benchmark.
>
> These are useful implementation measurements, but they do not establish
> end-to-end task latency, real-robot deployment, or comparative task throughput.
>
> For a deployment claim, benchmark the corrected frozen model and separate
> cold-start timing, steady-state inference, acquisition, preprocessing, and
> full-system timing.
<!-- reviewer-verbatim:R4:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes for scope limits: [index](master-experiment-index.md), [figure plan](reviewer-figure-revision-plan.md) and saved timing definitions distinguish corrected gate calls from legacy Intel prepared-input measurements.
- **Manuscript clarification sufficient?:** Yes if runtime remains secondary and no deployment/throughput claim is made.
- **New experiment genuinely required?:** Only for a deployment claim: a new corrected-model export/parity and stage-separated benchmark would be needed. Not in the minimum A/B/C plan.
- **Proposed exact action:** Move timing to implementation/supplement; distinguish first-call prediction latency from cold start and full-system time. Retain preprocessing/render/loading boundaries and model identity; do not update old artifacts or rank hardware throughput against task success.
- **Priority:** P2 — presentation and deployment-claim boundary.
- **Expected impact on scientific claim:** Preserves useful implementation measurements without inventing end-to-end or real-robot deployment evidence.

### F1

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F1:start -->
> F1. ARCHITECTURE AND SCORING DIAGRAMS
> ============================================================
>
> These are effective conceptual figures. Preserve the separation between runtime
> verification and independent physical scoring.
>
> In the final architecture figure, make the completed-ID feedback path explicit
> and show precisely where a gate-only image transformation enters.
>
> Ensure that "fail closed" means stopping authorization, not an unproven
> guarantee about the physical safety of the terminal state.
<!-- reviewer-verbatim:F1:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes for information-flow facts; current diagram needs the specific arrows/labels. See [F1 plan](reviewer-figure-revision-plan.md).
- **Manuscript clarification sufficient?:** Yes, through a later figure/caption revision; no diagram is changed now.
- **New experiment genuinely required?:** No.
- **Proposed exact action:** Draw completed-ID feedback into the rule, show gate-only image-transform entry, preserve separate online verification and independent scoring, and label fail-closed as stop authorization rather than certified safe state.
- **Priority:** P2 — architecture clarity.
- **Expected impact on scientific claim:** Clarifies actual authority and evaluation isolation.

### F2

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F2:start -->
> F2. DAG AND REGISTERED SCHEDULE
> ============================================================
>
> The distinction between prerequisite edges and registered execution order is
> important and is handled well.
>
> Combine or closely align these figures in the manuscript so that readers can
> immediately understand seven symbolic nodes, six execution phases, and six
> learned gate calls.
>
> Do not add schedule-order arrows to the prerequisite graph merely to make it
> look sequential.
<!-- reviewer-verbatim:F2:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes: the seven-node/six-phase/six-call mapping is established in [semantics](vla-label-and-boundary-semantics.md).
- **Manuscript clarification sufficient?:** Yes, through aligned graph/schedule artwork and caption.
- **New experiment genuinely required?:** No.
- **Proposed exact action:** Align prerequisite graph, registered order and gate-call bands; do not invent schedule-order edges in the DAG. Keep mug node7 in the initial parallel group without a separate learned decision.
- **Priority:** P2 — structural figure clarity.
- **Expected impact on scientific claim:** Prevents a visual implication of general DAG scheduling or seven learned choices.

### F3

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F3:start -->
> F3. EXECUTION FRAMES
> ============================================================
>
> The snapshots help readers understand the task. The identification of one
> preselected episode and the explanation that the initial and phase-1 images
> are identical are appropriate.
>
> The eight-frame grid can remain in the main paper. The enlarged walkthroughs
> are better suited to supplementary material.
>
> The most useful additional visual evidence would be a time-aligned
> successful-versus-failed handoff trace showing contact/retention events. More
> static successful snapshots would add less scientific value.
>
> The frames should not be presented as certifying contact history or estimating
> a population success rate.
<!-- reviewer-verbatim:F3:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Partly: saved preselected frames and readiness contact traces exist; no successful-versus-failed aligned trace figure is assembled in this planning phase.
- **Manuscript clarification sufficient?:** No prose-only substitution for the requested visual improvement; existing-data figure assembly is sufficient if complete comparable traces exist.
- **New experiment genuinely required?:** No new experiment is required when saved traces suffice. If a required interval is unavailable, disclose that before requesting new collection.
- **Proposed exact action:** Retain the eight-frame main grid and move enlarged walkthroughs to supplement. Predeclare an illustrative selection rule within one saved population, align traces to donor release, and show contact/retention/support. Never treat static frames as certification or population evidence.
- **Priority:** P2 — saved-log visual evidence.
- **Expected impact on scientific claim:** Adds mechanism-relevant evidence without multiplying successful snapshots or pretending selection is representative.

### F4

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F4:start -->
> F4. RECOVERY AND PHYSICAL PERTURBATION RESULTS
> ============================================================
>
> The effect sizes and denominators are understandable. However, placing recovery
> and severity results together risks encouraging comparison across different
> seed blocks.
>
> Keep the population distinction prominent. Reduce repetition of the
> registry-ablation plot between nearby figures.
>
> The visibility-fallback table is useful because it distinguishes fallback calls
> from affected episodes and states that per-seed outcomes, not merely totals,
> remain unchanged.
<!-- reviewer-verbatim:F4:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes for populations/outcomes; [figure audit](reviewer-figure-revision-plan.md) locates duplicate registry presentation on dossier pp.17–18.
- **Manuscript clarification sufficient?:** Yes through scientific-clarity layout/caption changes, not result changes.
- **New experiment genuinely required?:** No.
- **Proposed exact action:** Keep REC-100 seeds 2001–2100 separate from ROB-100 seeds 3001–3100; remove one duplicate registry-ablation presentation in the future layout. Preserve fallback-call versus affected-episode counts and unchanged per-seed outcomes.
- **Priority:** P2 — reduce duplication and cross-cohort confusion.
- **Expected impact on scientific claim:** Prevents visual comparison of distinct populations as a single controlled efficacy series.

### F5

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F5:start -->
> F5. HANDOFF AND READINESS FIGURES
> ============================================================
>
> The diagnosis/intervention separation is valuable.
>
> Resolve the 66-versus-68 certification mapping discussed above.
> Add explicit study labels to the diagnostic confusion matrix and the
> intervention comparison.
>
> Present the readiness threshold in rounded form in the prose, with the exact
> machine-readable value in the configuration.
<!-- reviewer-verbatim:F5:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes: [reconciliation](readiness-dwell-provenance-reconciliation.md) resolves the mapping and preserves metadata limitations.
- **Manuscript clarification sufficient?:** Yes through study labels, captions and appropriately rounded prose.
- **New experiment genuinely required?:** No.
- **Proposed exact action:** Label diagnostic confusion as READY-CONF and intervention comparison as DWELL-CONF. Keep66/93 versus 68/93 and37 versus 33 separate; write approximately 0.00349 rad in prose and retain 0.003489705660270892 in the frozen configuration.
- **Priority:** P2 — handoff figure traceability.
- **Expected impact on scientific claim:** Separates diagnosis from intervention and avoids false within-study inconsistency.

### F6

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F6:start -->
> F6. DATASET AND CLASSIFIER FIGURES
> ============================================================
>
> The trajectory/image/record breakdown is essential and should stay.
>
> The narrow heatmap range on p. 26 is disclosed, but the final caption should
> continue to prevent small numerical differences from appearing like large
> practical differences.
>
> Retain the label "original-label agreement" for image swaps.
> A collapse of agreement with the old label establishes sensitivity to changed
> input, not correct recognition of the replacement phase.
<!-- reviewer-verbatim:F6:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes: existing trajectory/image/record counts and original-label image-swap semantics are documented. [Figure plan](reviewer-figure-revision-plan.md) identifies the 96.8–98.0% heatmap range.
- **Manuscript clarification sufficient?:** Yes through caption/axis interpretation and retained source-unit counts.
- **New experiment genuinely required?:** No.
- **Proposed exact action:** Keep source/image/record breakdown; disclose narrow heatmap limits and prevent amplified differences being presented as practical gains. Retain original-label agreement for image swaps and do not infer correct replacement-phase recognition.
- **Priority:** P2 — classifier figure interpretation.
- **Expected impact on scientific claim:** Prevents dependence and label-change misinterpretations.

### F7

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F7:start -->
> F7. OFFLINE OOD FIGURES
> ============================================================
>
> These figures contain useful class- and trajectory-level detail, but the
> plotting regions and labels are too small relative to the surrounding
> explanatory boxes for a compact journal layout.
>
> Enlarge the plots and move much of the commentary into captions.
>
> Keep language sets categorical. For the asymmetric signed class-recall color
> scale, use clear zero labeling and provide numerical values or a supplementary
> table.
>
> Preserve the distinction between model variability and trajectory variability.
> Neither should be visually converted into independent replication of the whole
> experiment.
<!-- reviewer-verbatim:F7:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Partly: saved class/trajectory values exist and the signed scale has a zero tick; compact-layout readability and a numerical companion remain publication tasks.
- **Manuscript clarification sufficient?:** No prose-only fix for small plotting regions. Figure resizing plus saved-value supplementary table is sufficient; no new inferential interval is silently added.
- **New experiment genuinely required?:** No experiment. A3's uncertainty is separate saved-data analysis; numerical class-loss table can use retained values.
- **Proposed exact action:** Enlarge data regions, move commentary to captions, keep language sets categorical, retain zero and explicit asymmetric limits, and provide numerical signed-recall values or a supplementary table. Separate model SD from trajectory variation.
- **Priority:** P2 — journal-size readability and statistical fidelity.
- **Expected impact on scientific claim:** Makes OOD detail legible without implying independent replication or hiding scale asymmetry.

### F8

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F8:start -->
> F8. CLEAN AND CONTRAST RESULTS
> ============================================================
>
> These should be central main-paper results.
>
> The complete clean outcome matrix is transparent, but a compact paired-outcome
> table may communicate the main finding more efficiently, with the full matrix
> in the supplement.
>
> The contrast input examples and matched outcome table work well together.
> Keep the legal set {3,4}, observed prediction 2, and one-checkpoint scope
> visible.
<!-- reviewer-verbatim:F8:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes: [clean](../../artifacts/research/vla_closed_loop_50_analysis.json) and [contrast](../../artifacts/research/vla_closed_loop_contrast_analysis.json) support the proposed main-paper assets.
- **Manuscript clarification sufficient?:** Yes through main/supplement selection and exact captions.
- **New experiment genuinely required?:** No for existing presentation; W9's replication remains separate.
- **Proposed exact action:** Make a compact paired clean table central, move the full seed matrix to supplement, and retain contrast images/outcomes together. Keep legal set {3,4}, prediction 2, one-checkpoint scope and 30 stops/29 added failures visible.
- **Priority:** P2 — main result emphasis.
- **Expected impact on scientific claim:** Centers the matched agreement and unnecessary-veto mechanism without overgeneralization.

### F9

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F9:start -->
> F9. RUNTIME, ACT, AND LEGACY HARDWARE
> ============================================================
>
> These sections currently broaden the story more than they strengthen the
> central contribution.
>
> Move them to supplementary or implementation material unless they are updated
> and directly tied to a manuscript claim.
> Do not visually imply that the hardware timings and corrected closed-loop
> evaluation concern the same model and protocol.
<!-- reviewer-verbatim:F9:end -->

Response:

- **Assessment:** Agree.
- **Existing evidence resolves it?:** Yes: [index](master-experiment-index.md) distinguishes ACT development, corrected gate studies and legacy Intel model/protocol.
- **Manuscript clarification sufficient?:** Yes through relocation and explicit model/protocol captions.
- **New experiment genuinely required?:** No unless new deployment or competitive-policy claims are deliberately pursued; those are not part of this minimal revision plan.
- **Proposed exact action:** Move runtime, ACT and legacy hardware to supplement/implementation unless directly necessary to a bounded main claim. Do not visually connect legacy timings to the corrected five-checkpoint evaluation.
- **Priority:** P2 — narrative focus.
- **Expected impact on scientific claim:** Removes ancillary breadth from the main contribution without suppressing negative development history.

### F10

Reviewer concern and requested revision — verbatim:

<!-- reviewer-verbatim:F10:start -->
> F10. OVERALL ORGANIZATION AND WORDING
> ============================================================
>
> The documents are effective review aids, but the journal manuscript should be
> an argument rather than a catalogue of experiments and repeated warnings about
> what is not claimed.
>
> Use the main narrative:
>
> progress estimation
> → constrained authorization
> → physical evaluation
> → observed agreement and failure boundaries.
>
> Consolidate repeated caveats into precise captions and a focused limitations
> section.
>
> Minor editorial corrections:
> The navigation references in the review PDF do not consistently match the later
> clean/contrast section numbers.
> The numbered narrative in the companion document starts at 5 rather than 1.
> Audit cross-references and final figure numbering before submission.
>
> The actual related-work section and bibliography still need review; their
> completeness and citation accuracy cannot be assessed from the supplied
> pointers alone.
<!-- reviewer-verbatim:F10:end -->

Response:

- **Assessment:** Agree with the organization/citation requirements; the two specific reported editorial defects remain unlocated in the inspected current files, not dismissed.
- **Existing evidence resolves it?:** Partly: [figure/editorial audit](reviewer-figure-revision-plan.md) preserves both allegations verbatim. Current hashed PDF navigation matches inspected destinations, and no inspected companion narrative starts at 5. A separate stale Introduction roadmap is verified, not substituted as the answer.
- **Manuscript clarification sufficient?:** No for unresolved file/version identification; the remaining work is editorial/source coordination rather than experimental. Actual Related Work and bibliography are now linked for review.
- **New experiment genuinely required?:** No.
- **Proposed exact action:** Use progress estimation→authorization→physical evaluation→agreement/failure boundaries; consolidate caveats into captions/Limitations. Ask for the exact companion filename/version and erroneous PDF references before claiming those corrections complete. Audit final numbering and bibliography against actual content, preserve reviewer wording, and fix the separately verified roadmap only in a future manuscript revision.
- **Priority:** P2 — editorial integration; exact-defect source clarification outstanding.
- **Expected impact on scientific claim:** Creates a coherent argument while preserving uncertainty about review/version mismatches and citation completeness.

## R3 availability-to-claim and access plan

This is an access plan, not a public release or a permissions change. The private research repository remains the source of truth.

| Evidence/claim | Retained availability | Remaining limit / exact publication action |
| --- | --- | --- |
| Clean/contrast episode outcomes and gate decisions | Committed raw/analysis/audit files, configs and source hashes; study index provides selectors and versions | Include those paths and checksums in an author-approved reviewer-accessible bundle or private access grant. Local execution HEAD is not established merely by the recorded remote head. |
| Corrected classifier training/evaluation | All five corrected checkpoint files are committed under `artifacts/models/vla_planner_multiseed/seed_{seed}/checkpoint.pt`, with provenance, hashes, dataset manifests and evaluation records | Include actual committed weights in the reviewer-access manifest, and inventory remaining data/dependencies and distribution rights. A private committed file is not externally accessible without access; do not claim a complete training reproduction package until all required assets are available. |
| Labeled fresh transition examples | Committed JPEGs and records identified in the semantics inventory | Assemble annotations/plate from original bytes in a future publication-asset pass; do not relabel evaluation frames as training examples. |
| Historical recovery/readiness/dwell numbers | Retrospective numerical archive plus later study-specific files/protocols | Preserve exploratory versus confirmatory chronology, unknown exact run HEADs and inherited metadata contradictions. Private numerical preservation is not external validation. |
| Full-table ACT smoke results | Archived same-seed outcomes and training-family records | Exact evaluated checkpoint binding remains unknown; the particular historical smoke cannot be faithfully reproduced from a contemporary weight guess. No competitive ACT claim. |
| Unsupported readiness AUC | No verified provenance located | Omit the claim. A future recomputation would be a new analysis, not recovery of historical provenance. |
| Independent contact scoring / simulation calibration | Executable predicates and simplified scene/configuration | Do not equate inspectable simulator definitions with hardware validation or a physical-safety certificate. |
| Legacy Intel timing | Archived legacy model/export identity and prepared-input measurements | No corrected-model deployment claim; stage-separated corrected-model benchmarking would require a newly authorized study. |

Before submission, authors must choose a reviewer-access route and approve the exact artifacts, licenses, sensitive-data screening and access duration. Then provide a human-readable manifest plus checksums, pinned dependencies and reproduction commands only for supported claims. Make unavailable assets and the affected claims explicit. This phase commits planning material to the existing private remote only; it neither grants external access nor uploads private research elsewhere.

## Completion criteria and outstanding decisions

This phase is complete when the thirty faithful responses, scientific/provenance audits, three non-executable drafts and access/figure/statistics plans have passed verification and are committed/pushed to the private research remote. That does **not** mean the manuscript is ready for submission or every reviewer concern is closed.

Outstanding after this planning handoff:

- A's commissioning, physical predicates, complete-state harness, trained ablations and final protocol approval; B's implementation/final freeze. No experiment starts automatically.
- A3's validated saved-data interval analysis and new versioned outputs.
- W3's actual labeled transition plate and F3/F7 saved-data trace/numerical assets; manuscript/figure integration for all planned changes.
- W7's author decision on withdrawing ranking-value claims versus an isolated order-sensitivity study or genuine state-aware comparison; optional fixed-order C does not establish adaptive-ranking value.
- W8's color/marker-dependence question, currently unmeasured; any dedicated cue intervention must be separately designed and approved.
- F10's exact erroneous navigation references and the companion filename/version whose numbered narrative starts at 5. Preserve both concerns while seeking the specific source; a different verified roadmap defect does not resolve them.
- R3 reviewer access, missing historical provenance and final bibliography/claim-by-citation review. No public release is authorized.

## Verification and Git scope

Verification checks must cover exact quote preservation/30 unique reviewer IDs, all local links, strict JSON/YAML parsing, source hashes, protocol counts/no-execution flags, and byte identity of every one of the 4,462 baseline tracked blobs. Preserve all six unrelated pre-existing untracked files without opening or staging them.

The intended commit contains only fourteen new planning files: this memo, the verbatim review archive, the eight other research Markdown audits/plans, three DRAFT YAML protocols, and the new machine-readable index. The JSON index is ignored by the broad artifact rule and requires exact-path force-add; never use a broad add. Do not stage frozen manuscript, PDF, figures, code, data or old results. Push only to the verified private `research` remote, not `origin`. Record the resulting commit/push status in the user handoff; no completion commit can authorize an experiment.

Pre-commit verification completed: all 30 quoted reviewer items matched the supplied text exactly; every response contained the required assessment/evidence/action fields; all 287 local file links resolved; the three YAML designs parsed with execution disabled; the index contained 31 unique studies and 110 matching frozen-source hashes; and all 4,462 baseline tracked file blobs matched byte-for-byte, with zero changes. The final W7 distinction and committed availability of all five corrected checkpoints were independently checked. These checks certify this planning package's consistency, not experimental feasibility or completion of the outstanding reviewer revisions.
