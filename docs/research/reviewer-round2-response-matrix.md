# Reviewer Round 2 response matrix — design-stage disposition

Baseline HEAD: `000e0356926a20afac124aafaa574efbb5c46c91`. Completed scientific-evidence cutoff: `16166b661d4d593e43d005cb24e2e7f35fc6487f`. Status: **DRAFT_NOT_EXECUTION_READY**. No manuscript revision, training, inference, simulation, collection or new scientific outcome analysis is performed by this response matrix.

## Source fidelity and status meanings

The numbered headings below reproduce the author-supplied concern headings in Section AB of **AUTHOR APPROVAL — MISE JOURNAL REVIEW ROUND 2: EXPERIMENT D DESIGN, FEASIBILITY AUDIT, AND PROTOCOL DRAFT ONLY**, attachment `165550f9-f7d9-4f4d-af29-5a5a3acaecd2/Pasted text.txt`. The separately numbered external review's full text was not supplied with this instruction. Accordingly, the concern summaries below are explicitly operational summaries of the author's approval, **not invented verbatim reviewer quotations**. No original Round-1 W/A/R/F item is remapped to these IDs.

The six permitted classifications describe different parts of a response, and may coexist:

- **ADDRESSED BY EXISTING EVIDENCE**: a specific factual question is answerable from already committed source/results; this does not settle broader empirical criticism.
- **ADDRESSED BY D DESIGN**: the draft specifies a prospective way to test the question; no result or empirical resolution is implied.
- **REQUIRES D EXECUTION**: the empirical answer requires separately authorized implementation, commissioning, collection, fitting, inference and/or scientific analysis.
- **DEFERRED**: work is deliberately outside this phase or depends on a later author decision.
- **LIMITATION**: an unresolved scope or identifiability boundary must remain explicit.
- **REQUIRES WRITING ONLY**: supported clarification can be incorporated in a later authorized manuscript pass; paper files are untouched now.

Core documents: [design](reviewer-round2-experiment-d-design.md), [draft protocol](../../eval/research/reviewer_round2_experiment_d_protocol_draft.yaml), [boundary/model audit](reviewer-round2-boundary-audit-plan.md), [evaluator specification](reviewer_round2_evaluator_specification.md), and [resource audit](reviewer-round2-experiment-d-resource-audit.md).

| Author-supplied concern | Design-stage classification | Empirical disposition |
| --- | --- | --- |
| 3.1 supervision mismatch | ADDRESSED BY D DESIGN; REQUIRES D EXECUTION; LIMITATION | Not resolved empirically |
| 3.2 practical utility | ADDRESSED BY EXISTING EVIDENCE; ADDRESSED BY D DESIGN; REQUIRES D EXECUTION | Historical distinction established; D consequences unknown |
| 3.3 label timing / authorization | ADDRESSED BY EXISTING EVIDENCE; REQUIRES WRITING ONLY; LIMITATION | Exact implemented semantics recovered; original exploratory ordering remains unresolved |
| 3.4 contrast robustness | ADDRESSED BY D DESIGN; REQUIRES D EXECUTION; LIMITATION | Augmentation benefit and operating response unknown |
| 3.5 language contribution | ADDRESSED BY EXISTING EVIDENCE; REQUIRES WRITING ONLY; LIMITATION; DEFERRED | Narrower fixed-command framing recommended, not language equivalence |
| 3.6 deployment-aligned evaluation | ADDRESSED BY D DESIGN; REQUIRES D EXECUTION | Prospective endpoints defined; no D estimates |
| 3.7 Experiment-A operational detail | ADDRESSED BY EXISTING EVIDENCE; REQUIRES WRITING ONLY | Historical implementation clarified without repair or rerun |
| 3.8 B5 observability | ADDRESSED BY D DESIGN; REQUIRES D EXECUTION; LIMITATION | Separate stratum planned; unavailable history remains unavailable |
| 3.9 evaluator reproducibility | ADDRESSED BY EXISTING EVIDENCE; REQUIRES WRITING ONLY; LIMITATION | Committed definitions extracted; calibration and future-runtime validation not established |
| 3.10 generality / second task | DEFERRED; LIMITATION | Second task deliberately not executed |
| 3.11 monitoring related-work need | REQUIRES WRITING ONLY | Existing verified literature can support a later focused revision |

## 3.1 supervision mismatch

**Concern and required response.** The existing negative result may reflect progress-only targets rather than a failure of learned physical-validity monitoring. Comparing a full-progress model with a new validity dataset would confound supervision and training population. The author requests a controlled supervision-by-augmentation comparison on identical records where feasible (Sections A, E–H, U–V).

**Existing evidence.** The frozen builder labels active controller phase and command compatibility, not physical prerequisites. Both historical panels use success-conditioned source data; the image-only panel also changes target space, image multiplicity and optimizer-update count. The [boundary/model audit](reviewer-round2-boundary-audit-plan.md) documents these distinctions from source and all ten training-provenance records. This establishes what was trained, not how validity supervision would perform.

**Planned revision.** D1 uses one source-disjoint corpus with dual progress/physical labels and four cells P0/P1/V0/V1, five fitting seeds each, identical eligible records, shared ResNet-18/text/fusion capacity and training/selection budgets. Source identity—not image count or model count—is the sampling unit. The primary visible-B3 comparison is V0 minus P0 with fixed-panel aggregation and source-cluster uncertainty.

**Unresolved and scope.** B3/B5 produce only phase targets 3/5. Seven progress logits versus two validity logits differ by 1,285 final-layer parameters and require different readouts. The defensible interpretation is a matched-data **target plus necessary output/readout bundle**, not supervision alone or a fully supervised seven-phase policy. D1 execution is genuinely required; manuscript clarification alone cannot supply this comparison. Status: **ADDRESSED BY D DESIGN; REQUIRES D EXECUTION; LIMITATION**.

## 3.2 practical utility

**Concern and required response.** Correctly recognizing present invalidity need not improve eventual task completion under terminate-only authorization; useful intervention cannot be assumed from detection accuracy (Sections E and T).

**Existing evidence.** [Experiment A](useful-veto-study.md) already separates boundary truth from downstream schedule continuation and reports recoverable B5 target loss. Those results motivate the distinction but cannot predict fresh D outcomes or establish a causal recovery benefit.

**Planned revision.** D3 records once-only schedule continuations for generated final-test branches, then descriptively projects a **one-shot decision at that boundary**, followed by an unchanged schedule-only suffix if accepted. It separately reports current truth, decision, eventual completion, recovery increments, control/simulation-time increments, wall-time scopes and termination. A projection is not another executed gate-policy episode and depends on future adapter/trajectory validation. D2 supplies the separately executed full closed-loop comparison.

**Unresolved and scope.** Rejection is terminal noncompletion, not an invented successful recovery. Future physical state and suffix predictions of a stopped branch are unobserved. Avoided execution can coincide with lost task completion; no safety benefit or scalar utility is defined. D outcomes require execution; the conceptual separation is already supported. Status: **ADDRESSED BY EXISTING EVIDENCE; ADDRESSED BY D DESIGN; REQUIRES D EXECUTION**.

## 3.3 label timing / authorization

**Concern and required response.** Audit collector targets, transition timing and the exact distinction between phase classification and legal authorization, including the clean sequence `1,1,2,3,5,5` (Section Q).

**Existing evidence.** The [boundary audit](reviewer-round2-boundary-audit-plan.md) transcribes saved native-runtime records: B1/B5 use the eligible-phase route; B2/B3/B4/B6 use the latest-completed route. The collector advances controller bookkeeping before observing and applying the next action. Existing labeled transition pairs bracket retained active-label changes, not necessarily exact authorization instants. The old visualization lacks separately scored instantaneous physical-validity labels; those remain UNKNOWN rather than being retrospectively invented.

**Planned revision.** Carry the source-traced target equation, six-call table, exact runtime command, route labels and missing-field qualifications into later writing. D records will save target, eligible/completed bookkeeping, model prediction, legal set, route, independent truth and observability as distinct fields.

**Unresolved and scope.** Exact progress accuracy is not legal-set acceptance. Historical ordering before all initial exploratory rule/model development remains unresolved. Existing images are not a pristine D holdout or matched valid/invalid benchmark. No new experiment is needed for the factual timing/route clarification; any new near-transition accuracy analysis requires separate authorization. Status: **ADDRESSED BY EXISTING EVIDENCE; REQUIRES WRITING ONLY; LIMITATION**.

## 3.4 contrast robustness

**Concern and required response.** Test whether absent photometric augmentation explains the frozen progress gate's sensitivity; use prospectively chosen intermediate factors without claiming an unmeasured operating threshold (Sections M–P).

**Existing evidence.** The original trainer has no augmentation; frozen B establishes the old panel's contrast behavior. Neither proves that normally augmented training remains fragile or becomes robust.

**Planned revision.** D1 crosses a fixed photometric policy with target supervision. D2 fits five augmented full-progress models while retaining original data/split, class weighting, architecture, optimizer, epochs and checkpoint-selection rule; the original five checkpoints remain immutable. New matched environment seeds support gate-only factors 1.0/0.5/0.25. Held-out boundary images support the prospective response grid 1.0/0.8/0.5/0.375/0.25. Controller RGB is unchanged.

**Unresolved and scope.** All benefits remain unknown until execution. The bounded training policy does not explicitly include contrast 0.25 and must not be retuned after test access. Pointwise effects do not certify an exact failure threshold, arbitrary photometric robustness or noninferiority of clean acceptance. Status: **ADDRESSED BY D DESIGN; REQUIRES D EXECUTION; LIMITATION**.

## 3.5 language contribution

**Concern and required response.** Constant deployment text does not establish added language value; audit what stronger image-only comparisons can be reused without retraining (Section R).

**Existing evidence.** Five frozen image-only models have original held-out predictions/metrics and Experiment-A decisions/routes. Original test coverage is 555 unique images from four represented trajectories, not a saved fresh 8001-series image-only panel. VLA aggregate reports do not supply every exact canonical-command paired prediction. The existing phase-6 canonical-text control is not trained text-only evidence.

**Planned revision.** Recommend option B: narrow the manuscript to **no demonstrated added deployment value from constant text**. Reuse existing image-only evidence with objective/budget/precision caveats. Keep canonical text in all D1 cells solely for architecture matching. Optional new D image-only inference requires separate approval but no new image-only training.

**Unresolved and scope.** This is not proof that language never helps or that architectures are equivalent. Fresh or exact paired subset results cannot be manufactured from aggregate metrics. A properly controlled trained text ablation is deferred unless an affirmative language-contribution claim is retained; none is automatically authorized. Status: **ADDRESSED BY EXISTING EVIDENCE; REQUIRES WRITING ONLY; LIMITATION; DEFERRED**.

## 3.6 deployment-aligned evaluation

**Concern and required response.** Evaluate invalid continuation, false veto, task success, recovery and execution cost rather than generic classifier accuracy alone; preserve paired source-level uncertainty and missingness (Sections S–X).

**Existing evidence.** A/B already distinguish physical truth, authorization and terminal success, but do not answer the new factorial comparison. A's withheld primary remains withheld; B's orphan remains unknown.

**Planned revision.** D1 reports valid acceptance/false veto, invalid rejection/inappropriate continuation, balanced monitoring accuracy, exact progress accuracy, legal acceptance and routes. The primary is conditional on prespecified visible B3 valid-sham/isolated-loss pairs, requiring complete known records/annotations/predictions for all 50 assigned B3 sources and at least 30 qualifying pairs. Joint source resampling preserves branches/models. D2 specifies paired augmentation effects on task success over new matched environments; missing required outcomes withhold the relevant condition's inference. D3 reports operational consequences separately.

**Unresolved and scope.** The conditional primary is not all-assigned-source performance. Five fitted seeds are a fixed panel, not five extra physical populations. Minimum support is not a power guarantee; no replacement or available-case primary substitution is allowed. New estimates genuinely require D execution. Status: **ADDRESSED BY D DESIGN; REQUIRES D EXECUTION**.

## 3.7 Experiment-A operational detail

**Concern and required response.** Make the frozen physical mechanisms, matched timing, scorer authority, control synchronization and interruption accounting explicit without changing A (Sections B, D and Z).

**Existing evidence.** The [evaluator specification](reviewer_round2_evaluator_specification.md) recovers B3 opening fraction 0.80 / q 0.144 m; the −1.0-N drawer force for 30 ticks plus 15 settling ticks; a 45-tick zero-force sham; and B5 actuator index 11 held at **absolute +0.22 rad for all 15 ticks**, with original-target sham. The author corrected the original additive wording after a source discrepancy pause. Control/physics use 30/500 Hz with preserved substep credit. Assignment is not truth.

**Planned revision.** Incorporate these exact source definitions and deliberate-disturbance exception boundaries in later writing. Preserve A's three missing states, immutable outputs and withheld primary. D must receive its own adapter/namespace rather than changing A's allowlist.

**Unresolved and scope.** Static audit verifies implementation, not future disturbance effectiveness or new-runtime equivalence. Historical operational clarification needs no experiment. Future D commissioning does, under separate authority. Status: **ADDRESSED BY EXISTING EVIDENCE; REQUIRES WRITING ONLY**.

## 3.8 B5 observability

**Concern and required response.** Do not judge a single-frame model as failing an obvious visual test when the prerequisite requires history or privileged contact information (Sections K and T).

**Existing evidence.** The scorer separates current unsupported B-only grasp from a latched handoff certificate. Neither active phase nor a prior certificate alone establishes current retention. The historical corpus does not supply a general image-only reconstruction of contact history.

**Planned revision.** Keep B5 as a separately reported temporal/history or privileged stratum. Predefine current-image-observable, temporal/history-dependent and privileged/not-visually-observable categories; preserve unresolved annotation status. The proposed blind human cue/visibility process is combined with prefrozen physical-component rules before inference. B3 is the visible-primary stratum, subject to actual annotation and truth, not assignment.

**Unresolved and scope.** No temporal model or extra network state is added. Binary supervision cannot make unavailable history identifiable from one RGB image. Annotation staffing and future category support are not yet established. Fresh category-specific behavior requires execution; the information limit remains. Status: **ADDRESSED BY D DESIGN; REQUIRES D EXECUTION; LIMITATION**.

## 3.9 evaluator reproducibility

**Concern and required response.** Recover precise contact, support, history, dwell, timeout, synchronization and direct-write definitions; mark unverifiable details UNKNOWN (Section Z).

**Existing evidence.** The [source-fingerprinted evaluator specification](reviewer_round2_evaluator_specification.md) recovers the per-contact normal component cutoff `> 0.001`, Boolean/contact-set aggregation, two-jaw grasp, support proxy, handoff state machine and 1-s B-only retention, placement/drawer dwells, 180-s evaluator deadline, skill deadlines, inherited 7,500-step budget, and distinct A/contrast direct-write checks. It distinguishes nominal 30-Hz evaluation from 500-Hz physics and simulation time from wall time.

**Planned revision.** Transfer supported definitions and source references into the later methods/supplement without modifying their implementation. Future D must bind the same scorer/configuration and prove adapter preservation before execution.

**Unresolved and scope.** Force units follow the frozen protocol's simulation convention; independent SI/calibration validation is UNKNOWN. Short inter-update contacts are unobserved, not reconstructed. Complete containment, force closure and support direction are not implemented. A new D technical worker deadline is not yet frozen. These are disclosed limits, not silently strengthened certificates. Status: **ADDRESSED BY EXISTING EVIDENCE; REQUIRES WRITING ONLY; LIMITATION**.

## 3.10 generality / second task

**Concern and required response.** A second task with genuinely changed prerequisite structure could test breadth, but the author explicitly prohibits execution in this phase (Sections E and Y).

**Existing evidence.** The controller schedule, labels, numeric latest-completed summary, skill registry and physical evaluator are specialized to the current table-setting task. Additional seeds, colors or paraphrases do not create a second task.

**Planned revision.** Record **SECOND-TASK STUDY = DEFERRED PENDING EXPERIMENT-D RESULTS**. Reassess scientific value and implementation cost after supervision, augmentation and operational-value controls. A changed graph needs new controller/scorer/label commissioning and its own approved study.

**Unresolved and scope.** D cannot establish cross-task, broad scene or real-robot generality. No second-task cost or result is invented; narrow domain breadth remains a limitation even if D succeeds. Status: **DEFERRED; LIMITATION**.

## 3.11 monitoring related-work need

**Concern and required response.** Improve the monitoring/recovery comparison rather than adding generic related work (Section AB, item 3.11).

**Existing evidence.** [Verified references R07/R08/R13/R14](../../paper/references-v0.5.md), the [reference audit](../../paper/reference-audit-v0.5.md), and the [closest-work comparison](../../paper/revision_v05/closest_work_comparison.md) already provide a source trail for SayCan, Inner Monologue, REFLECT and DoReMi. This is an inventory of available literature evidence, not a newly verified claim that any system is experimentally equivalent to MISE.

**Planned revision.** In a later authorized writing-only pass, distinguish affordance/skill selection, planning feedback, failure explanation/correction and plan–execution monitoring from MISE's task-specific progress authorization, independent scorer and deterministic bounded recovery. State observation/control/recovery and evaluation-scope differences explicitly; retain all bibliographic caveats.

**Unresolved and scope.** Manuscript wording remains untouched now. Any additional paper or stronger priority claim requires direct source verification before use. No scientific experiment is required merely to improve this comparison. Status: **REQUIRES WRITING ONLY**.

## Author-review stop

This package supplies plans and recovered definitions, not empirical acceptance of Round 2. All five flags remain false: `execution_authorized`, `training_authorized`, `study_collection_authorized`, `model_inference_authorized`, and `scientific_analysis_authorized`. Experiment C, a second task, manuscript claim upgrades and scientific execution remain outside this approval. Stop after the design commit/push and obtain separate author direction.
