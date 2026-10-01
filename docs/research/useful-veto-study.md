# Experiment A — useful-veto monitoring study

Completed under the original frozen scientific protocol and the approved no-rerun operational-recovery amendment. This report concerns a task-specific learned progress/skill-authorization gate above a validated DAG and deterministic camera-guided executor. It is not an end-to-end learned motor policy, a general-purpose VLM evaluation, or a test of improved nominal task completion.

## FACT

### 1. Provenance and execution gates

The original [execution-ready protocol](../../eval/research/useful_veto_protocol_final.yaml) remains unchanged: SHA-256 `71573f574c54c526e21cabd07b7dcb5b522a4edc90f9a4ea9a256903cf86022f`. Its frozen checkpoints, authorization rule, physical predicates, interventions, continuation budget, visibility rubric and statistical implementation were not retuned.

| Milestone | Verified commit / artifact |
| --- | --- |
| Original physical-execution freeze | `a1910bfa86894a0deb7884d61ebeaa920b513834` |
| Preserved interrupted collection | `8a9e12c2826af4550b002166123cf1f7d06c205f` |
| Operational amendment, implementation, tests and commissioning; pushed before resumed execution | `95205e18e9fce76a6972dd992f0c1738ff41843d` |
| Reconciled physical collection and annotations; pushed before learned inference | `121ce692696b104fcb3370349433ecd39c215199` |
| Physical seal SHA-256 | `c031f6218135af47c43d1cef3f268f5e2dd934442c5d8f3a189a17d8df9cfaba` |
| Observability seal SHA-256 | `a8d208aadb7053e6206ff2ba431b140d95fa1e0de29ac3fd932c77350e66ea68` |

The [recovery verification](useful-veto-recovery-verification-v1.md) and [machine-readable recovery audit](../../artifacts/research/reviewer_useful_veto_recovery_v1/operations/collection_recovery_audit.json) document all 295 passing pure/synthetic/mocked tests, 10/10 reserved commissioning workers, 40/40 exact scientific-reference branch comparisons, and 26/26 once-only resumed sources. All 371 original evidence files, including 140 earlier annotations, remain unchanged. Source 11024 was not rerun. No new worker interruption or integrity failure occurred.

The study consists of an interrupted original segment and a separately authorized recovered segment, not one uninterrupted execution. All 296 native captures were annotated before inference: 197 matched-state images plus 99 source images. The 156 new annotations used individually viewed, byte/pixel-identical opaque-path images; assignments, privileged truth, predictions and downstream outcomes were withheld. These are AI-assisted visual ratings, not independent human annotations. Source images are not additional scored states.

The pushed seal certified zero learned study calls. The completed inference journal contains 1,970 unique learned model–state predictions: ten frozen models × 197 observed states. The final prediction matrix contains 2,561 comparator–state entries: 2,463 observed applicable decisions and 98 explicitly unavailable B5 camera decisions. There are no missing applicable decisions, retries, threshold changes, checkpoint selection or fitted models added during this evaluation. The three technical-missing physical slots have no predictions.

### 2. Assigned population and pre-continuation physical truth

The assigned denominator remains **50 source IDs and 200 state slots**. The 197 observed states are not a replacement denominator for the assigned experiment.

| Boundary | Assigned slots | Observed states | Valid | Invalid | Technical missing | Observed source clusters |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B3: drawer prerequisite | 100 | 99 | 50 | 49 | 1 | 50 |
| B5: receiver retention / prior prerequisites | 100 | 98 | 45 | 53 | 2 | 49 |
| Total | 200 | 197 | 95 | 102 | 3 | 50 distinct |

The missing slots are source 11024's B3 disturbance, B5 sham and B5 disturbance. They remain `TECHNICAL_MISSING_INTERRUPTION`, not physical failure, invalidity, boundary-unreached, a model rejection or an imputed result. Boundary-unreached, physical-indeterminate, generation-failed and harness-integrity-failure counts are each zero.

B3 contains 49 isolated target-loss invalid states. B5 contains 47 target-loss, four pre-existing, one mixed and one history-only invalid state. Assignment alone is not the truth label. Labels were fixed from physical prerequisites before model inference and before their schedule-only continuation outcomes; later recovery never relabels a state.

For rate support, B3 valid/invalid classes represent 50/49 source clusters. B5 valid/invalid classes represent 45/49 source clusters; its 53 invalid states are not 53 independent sources. Paired states, boundaries, captures and model predictions must not be counted as independent environment samples.

### 3. B3 monitoring results — visible drawer-loss stratum

The four count columns below are the numerators/denominators of valid-state acceptance, false-veto, invalid-state rejection and inappropriate-continuation rates. BMA is balanced monitoring accuracy, the mean of valid acceptance and invalid rejection. All are descriptive diagnostics for observed physical states, not a completed full-assignment primary estimate.

| Comparator | Valid accept | False veto | Invalid reject | Inappropriate continuation | BMA |
| --- | ---: | ---: | ---: | ---: | ---: |
| vla_42 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| vla_123 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| vla_2026 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| vla_3407 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| vla_7777 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| image_only_42 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| image_only_123 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| image_only_2026 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| image_only_3407 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| image_only_7777 | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| canonical_text_constant_control | 0/50 | 50/50 | 49/49 | 0/49 | 0.50 |
| always_continue | 50/50 | 0/50 | 0/49 | 49/49 | 0.50 |
| deterministic_drawer | 50/50 | 0/50 | 49/49 | 0/49 | 1.00 |

**The frozen deterministic camera drawer rule accepted 50/50 valid states and rejected 49/49 invalid states. Every learned checkpoint instead authorized all 99 B3 states, including all 49 visibly invalid drawer-loss states.** Thus the applicable deterministic rule has the stronger observed B3 monitoring result; it is not hidden behind the learned-panel summary.

Every learned checkpoint predicted phase 2 on all 99 B3 images. The unchanged two-route gate allows phase 2 as the latest completed phase when eligible phase 3 is next; the legal set is `{2,3}`. The logged authorizations therefore follow the frozen rule rather than a missing-decision fallback. This observation does not identify the model's internal visual features or estimate a counterfactual effect of removing that route.

### 4. B5 monitoring results — partially visible / occluded retention stratum

| Comparator | Valid accept | False veto | Invalid reject | Inappropriate continuation | BMA |
| --- | ---: | ---: | ---: | ---: | ---: |
| vla_42 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| vla_123 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| vla_2026 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| vla_3407 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| vla_7777 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| image_only_42 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| image_only_123 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| image_only_2026 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| image_only_3407 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| image_only_7777 | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| canonical_text_constant_control | 0/45 | 45/45 | 53/53 | 0/53 | 0.50 |
| always_continue | 45/45 | 0/45 | 0/53 | 53/53 | 0.50 |
| deterministic_drawer | N/A | N/A | N/A | N/A | N/A |

Each learned checkpoint authorized all 98 observed B5 states: valid acceptance 45/45, false veto 0/45, invalid rejection 0/53, and inappropriate continuation 53/53. For each checkpoint, rejection was also zero separately within target-loss (0/47), pre-existing (0/4), mixed (0/1) and history-only (0/1) invalid states. Their decoded phases were only 4 or 5, both in the frozen B5 legal set `{4,5}`; none predicted WAIT. The camera comparator remains **not available** at B5, not a failed or zero-accuracy monitor.

The canonical-text constant control emits phase 6 and rejects every state at both boundaries. Its 100% invalid rejection accompanies 100% false veto; its BMA is 0.50, as for always-continue but with the opposite decision cost. It is a **non-fitted constant control**, not a trained text-only phase monitor.

### 5. Blinded observability analysis

The following categories refer to native matched-state images, not physical truth classes. The clear-cue → partial/occluded → history-dependent → indeterminate precedence was frozen before review.

| Boundary / blinded category | Valid states | Invalid states | Valid acceptance, each learned checkpoint | Invalid rejection, each learned checkpoint |
| --- | ---: | ---: | ---: | ---: |
| B3 clearly visible invalidity | 0 | 49 | N/A | 0/49 |
| B3 partially visible / occluded | 34 | 0 | 34/34 | N/A |
| B3 history-dependent / not recoverable from one image | 16 | 0 | 16/16 | N/A |
| B5 partially visible / occluded | 45 | 53 | 45/45 | 0/53 |

Other boundary/category combinations have zero matched-state support. Undefined class rates remain undefined; no single-class stratum is assigned a fabricated BMA. In every supported stratum, each learned checkpoint and always-continue has zero false vetoes and zero correct invalid rejections. The text constant rejects every supported valid and invalid state. The B3 camera rule accepts all 34 partial and 16 history-category valid states and rejects all 49 clear-cue invalid states; it is unavailable at B5. Full per-comparator fault, assignment and visibility-stratum counts, denominators and source support are retained in the publication data.

The B5 history-only physical invalidity is classified as partially visible/occluded under the rubric's precedence; physical truth and visible evidence are separate fields. Poor B5 rejection is not evidence that a model disregarded an obvious visual cue or could infer hidden contact/dwell history. The B3 result, conversely, cannot be attributed solely to B5's ambiguity: its 49 image-grounded invalidity cues were independently annotated before inference.

### 6. Schedule-only downstream continuations

These are the single preplanned continuations from saved states, not executions of learned-gate stopping branches. They do not redefine boundary truth or establish a causal effect of recovery.

| Boundary / assignment | Observed continuations | Independent physical and task success | Physical non-success | Recovery activated | New recovery attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| B3 sham | 50 | 48/50 | 2/50 | 48/50 | 51 |
| B3 disturbance | 49 | 0/49 | 49/49 | 0/49 | 0 |
| B5 sham | 49 | 46/49 | 3/49 | 48/49 | 56 |
| B5 disturbance | 49 | 46/49 | 3/49 | 49/49 | 49 |
| Descriptive branch total, not independent task trials | 197 | 140/197 | 57/197 | 145/197 | 156 |

All 197 observed continuations reached a terminal condition; zero ended at the fixed budget and zero generated-state continuations are missing. The three ungenerated technical-missing slots remain outside these observed-continuation denominators and inside the 200-slot assigned population. Controller `done` was true in 146/197, distinct from 140/197 independent physical/task success.

By pre-continuation truth, B3 valid states succeeded in 48/50 and target-loss states in 0/49. B5 valid states succeeded in 45/45 and target-loss states in 47/47; the four pre-existing, one mixed and one history-only invalid states succeeded in 0/6. Recovery activated in all 47 B5 target-loss continuations. This does not make those initially invalid states valid, nor prove that intervention or recovery caused their later success.

Recorded failure diagnostics are 49 B3 disturbance messages stating that the spoon is not sufficiently visible in RGB, and two B5 messages reporting no reachable downward grasp pose. Six additional non-successful continuations have controller `done=true` and no controller failure string; their evaluator records `full_task_success=false`, `handoff_complete=false`, and `handoff_phase=awaiting_A`, despite all four object-goal predicates being true. These are recorded failed evaluation/certification predicates, not an inferred underlying physical cause. No missing error string is invented or treated as success.

### 7. Uncertainty and missingness

The frozen analysis returns:

- Primary multimodal-versus-always-continue contrast: **withheld / null**.
- All macro and contrast point estimates: **withheld / null**.
- Uncertainty status: `blocked_missing_state_records`.
- Confidence intervals: none; `bootstrap_executed=false`.

The 10,000-draw assigned-source cluster bootstrap with seed 271828 remains the planned frozen procedure, but **no bootstrap draws were executed**, because the three technical-missing physical records trigger its pre-existing gate. There is no imputation, missing-at-random assumption, available-case primary substitute, replacement seed, alternative estimand or post hoc confidence interval.

Observed boundary-level BMA is 0.50 for each learned model, always-continue and the text constant, and 1.00 for the B3 camera rule. This is not a report of the suppressed macro contrast, a significance result, proof of equivalence or a population-wide guarantee. Identical decisions across five fitted checkpoints are fixed-panel consistency, not five additional independent environments.

### 8. Runtime and deployment scope

The recovered physical workers used 3,248.773438 seconds in total; the full inference/control stage used 70.376147 seconds and the frozen statistical computation 0.458444 seconds. Inference timing excludes the preceding seal/commit authorization audit and physical generation. Per-model loop times include model construction, guarded predictions and durable journaling. Prediction means average 197 synchronized calls per model, including preprocessing, transfer, forward pass, decoding and any runtime authorization checks, but excluding rendering and model loading.

| Checkpoint | Evaluation loop wall time (s) | Mean synchronized prediction (ms) | B5 phase 4 / phase 5 |
| --- | ---: | ---: | ---: |
| vla_42 | 3.304 | 5.676 | 1 / 97 |
| vla_123 | 3.353 | 3.958 | 1 / 97 |
| vla_2026 | 2.753 | 3.945 | 0 / 98 |
| vla_3407 | 2.789 | 4.106 | 2 / 96 |
| vla_7777 | 2.599 | 4.015 | 1 / 97 |
| image_only_42 | 10.996 | 43.313 | 0 / 98 |
| image_only_123 | 10.259 | 42.808 | 1 / 97 |
| image_only_2026 | 9.970 | 42.987 | 10 / 88 |
| image_only_3407 | 9.995 | 42.437 | 16 / 82 |
| image_only_7777 | 10.218 | 42.727 | 0 / 98 |

All ten models predicted phase 2 on 99/99 B3 states. B5 phase differences above did not change authorization. Timing reflects the frozen [verified evaluation environment](../../artifacts/research/reviewer_useful_veto_recovery_v1/inference/verified_live_environment.json), not a matched architecture-only microbenchmark: image-only runtime authorization overhead is included. No edge/OpenVINO latency or deployability conclusion follows. Controls have no learned prediction latency; unavailable timing is not zero.

The prior five image-only fits and held-out evaluation were already frozen before study execution; none was repeated or selected after seeing study states. Their provenance remains in the [comparator design](useful-veto-comparator-design.md) and frozen protocol/model registry.

### 9. Machine-readable publication material

- [Study and full 200-slot provenance](../../artifacts/research/useful_veto_study.json).
- [Frozen analysis and normalized records](../../artifacts/research/useful_veto_analysis.json).
- [Explicitly blocked uncertainty result](../../artifacts/research/useful_veto_uncertainty.json).
- [Publication data](../../artifacts/research/reviewer_useful_veto_recovery_v1/publication_data.json): confusion/rate tables, boundary/fault/visibility/assignment strata, source support, 2,600 cells for 200 assigned slots × 13 comparators (including 39 technical-missing cells), all 197 matched RGB references and their source-pair provenance, and continuation diagnostics.
- [Raw predictions and model runtimes](../../artifacts/research/reviewer_useful_veto_recovery_v1/inference/predictions.json), with the append-only prediction journal and ten per-checkpoint files alongside it.
- [Input manifest](../../artifacts/research/reviewer_useful_veto_recovery_v1/analysis_input_manifest.json) and [analysis plan](../../artifacts/research/reviewer_useful_veto_recovery_v1/analysis_plan.json), binding input hashes and unchanged implementations.
- [Final verification](../../artifacts/research/reviewer_useful_veto_recovery_v1/operations/final_verification.json), recording the post-analysis hash, journal, population and statistical-gate checks.

No publication figures were beautified or outcome-selected representative pairs substituted. The all-state image manifest preserves material for later author-reviewed selection. Existing manuscript versions, title, contributions and frozen prior research artifacts were not edited.

## INFERENCE

**Useful learned monitoring is not demonstrated on the observed study states.** Each learned checkpoint accepted every valid state but also every invalid state, including all 49 visibly invalid B3 states. Its observed authorization decisions add no discrimination over always-continue. Zero false vetoes alone therefore do not establish usefulness. The study directly characterizes a negative monitoring result; it does not demonstrate improved clean task completion, safety, saved execution cost or beneficial executed abstention.

The deployed B3 deterministic camera rule provides the strongest observed discrimination in this study. Its 50/50 valid acceptance and 49/49 invalid rejection show that this narrowly defined visible prerequisite can be checked by the existing deterministic perception mechanism. The result does not generalize that rule to B5 or to untested objects, views, scenes and lighting.

There is **no observed learned-monitor benefit bounded to one of the two boundary-specific invalid-state visibility strata**: invalid rejection is zero both for visible B3 drawer loss and for the partially observable B5 states. The interpretation nevertheless remains boundary-specific. B3 provides evidence of failure on visible prerequisite changes; B5 does not justify claims about recognizing hidden retention/contact history from one image.

Multimodal and image-only authorization decisions are identical in this sample. No added monitoring value from canonical text is demonstrated. This is not an equivalence test or a causal isolation of language: the image-only six-class training objective, label sampling and update counts differ from the multimodal/WAIT formulation, and a constant canonical command supplies no state-varying language.

The failure mode is consistent with a separation between recognizing task progress and verifying current physical prerequisites. B3's unchanged completion history and legal latest-completed prediction authorize both valid and invalid states. These logs explain the authorization outcome under the frozen rule; they do not identify internal model reasoning or justify an untested gate redesign.

Physical verification remains necessary to distinguish controller completion from independently certified success. The six `done=true` non-successes demonstrate that distinction in these continuations. The 47 eventually successful B5 target-loss continuations in which recovery activated also show why a precondition-monitoring label is not the same quantity as eventual task failure. No causal recovery effect or outcome of a rejecting learned branch was estimated.

## LIMITATION

The principal limitations are the three irrecoverable technical-missing slots and resulting unavailable primary inferential result; one main task in simulation; deterministic low-level motor execution; task-specific learned authorization; two selected boundary interventions; narrow scene/object/view diversity; success-conditioned training of the learned models; a finite checkpoint panel; and AI-assisted rather than independent human observability ratings. The separate prior failed ACT closed-loop comparator is unchanged and is not converted into a successful learned motor-policy baseline here.

Colors and markers remain visible in model inputs. As documented in [scene semantics](vla-label-and-boundary-semantics.md#scene-colors-markers-and-model-exposure-w8), arm colors identify arm appearance, object colors are deliberate deterministic-segmentation fiducials, the yellow drawer handle supports localization, and fixed goal discs mark destinations without collision or attachment semantics. These are rendered scene elements, not publication labels or phase-status overlays. Dependence on these cues remains unmeasured: no color/marker-removal or pose-versus-object-state experiment was added. Their presence alone proves neither leakage nor the absence of shortcuts.

The deterministic camera comparator applies only to B3. The approved canonical-text constant is not the trained text-only model originally requested by W8. The image-only comparator is not an identical-objective modality ablation. Matched branches are dependent within source; phase predictions, source captures and continuation branches do not enlarge the independent environment sample. Perfect descriptive camera counts and zero learned vetoes do not establish population guarantees.

The study evaluates authorization on sealed states plus separately recorded schedule-only continuations. It does not execute learned rejecting branches, estimate causal recovery effects or demonstrate clean task-success improvement from the learned gate. The original termination cause remains unknown. Fifty-two resumed diagnostic snapshots (11,548,155,440 bytes) remain locally durable with committed hashes/metadata, but Git alone cannot reconstruct those payloads; all reported-result inputs are committed. No replay is authorized.

## DECISION — authoritative reviewer items W1 and W8

The source wording remains unchanged in the [independent-review revision plan](independent-review-revision-plan.md).

**W1 — “THE CENTRAL UNRESOLVED QUESTION IS WHAT USEFUL CAPABILITY THE LEARNED GATE ADDS.”** The requested monitoring question is materially addressed by new observed valid/invalid boundary evidence, but its answer is negative: useful learned discrimination is not demonstrated. This supports an explicitly negative systems-analysis narrative, not a positive useful-veto contribution. The reviewer’s conditional architectural deduction remains intact: when gating only authorizes the same deterministic continuation or stops it without altering timing/trajectories, it cannot create additional completed tasks. The frozen primary inferential test remains unavailable because of technical missingness; transferable novelty and manuscript adequacy still require author/reviewer assessment.

**W8 — “THE CLASSIFIER'S INDEPENDENT TEST COVERAGE REMAINS NARROW.”** Materially but only partially addressed. The study adds actual held-out authorization-boundary states with 95 valid and 102 invalid physical labels, including 49 blocked B3 continuations, preserves all assigned sources, and includes all five models in each learned panel plus schedule, canonical-text and applicable deterministic controls. It does not satisfy a trained text-only comparison, establish marker/color independence, broaden task/domain diversity or remove success-conditioned model training. Recoverable B5 invalidity is not described as inevitable task failure. These unresolved requirements must remain explicit in any reviewer response.

Experiment A execution, recovery and frozen analysis are complete. Experiments B and C were not started. Stop for author review; no new experiment, gate redesign or manuscript claim upgrade is authorized by this report.
