# Round 2: boundary labels, authorization, and model-comparison feasibility

Status: **DESIGN AND STATIC AUDIT ONLY — NOT EXECUTION READY**. Baseline manuscript commit: `000e0356926a20afac124aafaa574efbb5c46c91`; completed scientific-evidence cutoff: `16166b661d4d593e43d005cb24e2e7f35fc6487f`. No model was imported, loaded, trained, or evaluated; no simulator or new scientific analysis was run for this document. Exact saved records are transcribed below. Proposed evaluations require separate author approval.

Companions: [Experiment-D design](reviewer-round2-experiment-d-design.md), [draft protocol](../../eval/research/reviewer_round2_experiment_d_protocol_draft.yaml), and [evaluator specification](reviewer_round2_evaluator_specification.md). Historical A/B files and all manuscript files remain unchanged.

## 1. What the existing classifier target actually means

The collector calls `controller.advance()`, checks terminal/failure status, records `env.observe()` and the **updated** `controller.active_step.id`, then applies the selected action with `env.step(action)`. See [collector](../../scripts/collect_full_task_data.py), lines 91–154. At a transition, controller advancement can change the active ID before executing the next physical action. `task.step_id` and the separate motion-segment string `task.phase` are not interchangeable.

The [dataset builder](../../scripts/build_vla_planner_dataset.py), lines 179–197 and 240 onward, samples every tenth recorded observation and uses `task.step_id`, not contact state or physical completion. For each retained successful-source image with active phase `a`, it creates:

| Command kind | Actual target | Interpretation |
| --- | --- | --- |
| Full-task phrase, including `Set the table.` | `a` | Active registered execution phase |
| Matching phase-specific phrase | `a` | Catalog command matches active phase |
| One sampled incompatible phase phrase | `0` | Command/active-phase mismatch; not physical-invalidity supervision |

The successful-source filter is explicit in [full-task data reader](../../src/mise/learning/full_task_data.py), lines 25–51. Original records contain three dependent command variants per image. Removing text while keeping all three labels would produce incompatible labels for identical visual inputs. The existing six-class image-only comparator deliberately avoids this contradiction by retaining one active-phase target per unique image; it is therefore not an identical-objective modality ablation.

Under the proposed D1 canonical-command-only corpus, the progress target is the saved active phase at the frozen boundary: **3 at B3 and 5 at B5**, for source, sham, and disturbed descendants alike. A physical disturbance must not rewrite the scheduler phase or target. Physical validity is a separately scored field. An invalid state can correctly retain the progress target 3 or 5.

## 2. Exact saved clean authorization sequence

Source: [seed 9001 / checkpoint 2026 visualization manifest](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json), `frames[1]` through `frames[6]`, particularly each saved `decision`, `active_step`, and `completed_steps`. These are existing runtime observations, **not training examples**. The following is a transcription and deterministic legal-set reconstruction, not inference or an accuracy estimate.

The frozen rule in [controller](../../src/mise/full_task.py), lines 648–721, is:

`latest = max(completed_ids intersect {1,2,3,4,5,6})`, when nonempty;
`legal_set = {eligible_phase} union {latest}`, when `latest` exists;
accept `prediction == eligible_phase` first, otherwise accept `prediction == latest`, otherwise terminate. Symbolic node 7 is excluded from `latest`. Acceptance prepares the already scheduled phase, not the predicted class. Class 0 is rejection, not an implemented wait-and-observe action.

| Boundary | Simulation s (display rounded) / saved control index | Eligible phase | Completed IDs; latest | Collector-target interpretation under canonical command | Saved prediction | Legal set | Saved acceptance / route |
| --- | --- | ---: | --- | ---: | ---: | --- | --- |
| B1: drawer/mug start | 0.6 / 0 | 1 | `[]`; none | 1 | 1 | `{1}` | Accept / `eligible_phase` |
| B2: plate start | 21.5 / 627 | 2 | `[1,7]`; 1 | 2 | 1 | `{1,2}` | Accept / `completed_phase_progress` |
| B3: retrieval start | 40.5 / 1197 | 3 | `[1,7,2]`; 2 | 3 | 2 | `{2,3}` | Accept / `completed_phase_progress` |
| B4: handoff start | 68.5 / 2037 | 4 | `[1,7,2,3]`; 3 | 4 | 3 | `{3,4}` | Accept / `completed_phase_progress` |
| B5: spoon-placement start | 84.0 / 2502 | 5 | `[1,7,2,3,4]`; 4 | 5 | 5 | `{4,5}` | Accept / `eligible_phase` |
| B6: fork start | 109.0 / 3252 | 6 | `[1,7,2,3,4,5]`; 5 | 6 | 5 | `{5,6}` | Accept / `completed_phase_progress` |

All six saved commands are exactly `Set the table.`. The sequence `1,1,2,3,5,5` therefore has eligible-route acceptance at B1/B5 and completed-route acceptance at B2/B3/B4/B6. Legal-set acceptance must not be reported as exact active-phase accuracy. The hypothetical collector-target column explains the labeling rule; it does not create supervised labels on evaluation frames.

### Physical truth and observability must stay separate

| Boundary | Prerequisite/context that must be distinguished from the progress label | Actual boundary physical-validity label in this visualization | Observability qualification |
| --- | --- | --- | --- |
| B1 | Initial scene and task start; not a completed drawer label | **UNKNOWN / not stored as an A-style boundary truth label** | No invalid-state category is assigned retrospectively |
| B2 | Drawer/mug routine has ended; online camera checks differ from independent physical certification | **UNKNOWN / not stored** | Visible endpoints do not provide all historical predicates |
| B3 | Drawer-access prerequisite; A/D scorer requires opening fraction at least 0.80 (`q >= 0.144 m`) | **UNKNOWN / not rescored here** | Drawer loss is the planned current-image-observable stratum; no new visual annotation is made here |
| B4 | Commanded spoon presentation is not independent grasp certification | **UNKNOWN / not stored** | Contact/history may be unavailable from one RGB frame |
| B5 | Current receiver retention plus contact/history conditions; latched prior handoff certification alone is insufficient | **UNKNOWN / not rescored here** | Temporal/history dependent or privileged/not visually observable, as appropriate |
| B6 | Spoon-placement endpoint and bounded recovery are not a new progress target definition | **UNKNOWN / not stored** | Camera placement checks do not replace independent evaluator truth |

The saved episode-level success does not fill these missing instantaneous labels. Do not run the current physical scorer against old snapshots merely to complete this table. Experiment-A records already possess separately scored physical truth; use those historical labels without reinterpretation.

### Required future audit-row schema

One row must identify `study_id`, `source_id`, `source_seed`, `split`, `boundary_id`, `branch_assignment`, `snapshot_sha256`, native image path/hash, model ID/hash, exact text, simulation time and control index. It must additionally retain:

| Field | Authority and missing-value rule |
| --- | --- |
| `eligible_phase`, `completed_ids`, `latest_completed_phase` | Saved controller bookkeeping; not network inputs |
| `physical_prerequisite_definition` | Versioned evaluator rule and configuration hash |
| `collector_target`, `target_status` | Saved active phase; distinguish `stored` from `hypothetical_rule_interpretation` on historical visualizations |
| `prediction`, `legal_set`, `authorized`, `acceptance_route` | Saved model output and fixed adapter; no inference during this phase |
| `physical_validity`, `truth_components`, `truth_status` | Frozen independent scorer; never branch assignment, prediction, or later task outcome |
| `observable_category`, `annotation_basis`, `annotator_status` | Prospective observable / temporal-history / privileged categories; never inferred from model success |
| `provenance_pointer` | Exact source record path, record key/JSON pointer and hash |

Binary validity monitors additionally record `predicted_validity`, `decision_adapter=valid_continuation_only`, and `phase_acceptance_route=NOT_APPLICABLE`. Do not fabricate eligible/completed phase routes for a binary classifier. Missing or unavailable truth remains explicit; unavailable is not false.

## 3. Saved transition-adjacent frames: sufficient for what?

The [existing labeled-frame provenance](../../paper/figures/v05/figs03_labeled_transitions.provenance.json) already records ten seed-8001 images from the first registered fresh-holdout source. These are the nearest **retained** observations around each sampled active-ID change. Original metadata members were archived byte-identically under [fresh-source metadata](../../paper/revision_v05/frame_sources/fresh_seed8001_metadata). No model predictions or physical labels are added by those arrays.

| Sampled active-label change | Recorded observation indices | Original action indices | Elapsed simulation seconds (rounded) |
| --- | --- | --- | --- |
| 1 to 2 | 200 / 210 | 600 / 630 | 20 / 21 |
| 2 to 3 | 390 / 400 | 1170 / 1200 | 39 / 40 |
| 3 to 4 | 670 / 680 | 2010 / 2040 | 67 / 68 |
| 4 to 5 | 830 / 840 | 2490 / 2520 | 83 / 84 |
| 5 to 6 | 1080 / 1090 | 3240 / 3270 | 108 / 109 |

These times are elapsed since collector origin, not the absolute runtime clock used by the separate seed-9001 table. Source observations were recorded at 10 Hz and the classifier builder retained every tenth observation: the illustrated retained pairs are about one second apart, not adjacent 30-Hz controller ticks. Exact transition instants need not be included. The images carry actual sampled full-task catalog commands, not uniformly canonical runtime text.

Feasibility judgments:

- **Sufficient now:** illustrate label timing, retain exact source targets and commands, and verify the six-call runtime acceptance routes separately. Existing Figure S3 already does the labeled-image illustration; no redraw is required for this planning phase.
- **Potentially sufficient after separate analysis/inference approval:** a prespecified historical success-conditioned near-transition phase-classification analysis, using all eligible existing source trajectories and a fixed temporal window. Availability of individual model predictions must be checked first; summary confusions cannot recover per-image errors. Native source arrays can improve temporal alignment without collecting new states, but do not supply independent physical validity.
- **Not sufficient:** a pristine Experiment-D source-disjoint test population; exact authorization-time prerequisite labels at all boundaries; matched physical valid/invalid branches; or a history-aware failure benchmark. Per-frame completed-ID lists and independent physical predicates are absent from these classifier records. Old seeds/images have already been used in published evaluation and cannot become untouched D final-test sources.

Do not select only visually persuasive transition pairs for a numerical result. Do not transfer labels, success, or timings between seed 8001 and seed 9001.

## 4. Frozen architecture and ten-fit provenance audit

Read-only source audit covered the full [VLA trainer](../../scripts/train_vla_planner.py), [VLA architecture](../../src/mise/learning/vla_planner.py), [image-only trainer](../../scripts/train_useful_veto_image_only.py), and [guarded image-only architecture/runtime](../../src/mise/learning/useful_veto_image_only.py). The ten provenance JSONs below were inspected as data; checkpoints were not loaded.

The VLA architecture uses ImageNet-1K V1 ResNet-18, pooled visual dimension 512, visual projection `512 -> 256` with GELU/LayerNorm, learned 96-dimensional token embeddings and masked mean pooling, text projection `96 -> 96`, then fusion `352 -> 256`, GELU, dropout 0.1, LayerNorm, and `256 -> 7`. Input is RGB resized bilinearly to 128 square, float32 `/255`, ImageNet mean `(0.485,0.456,0.406)` and SD `(0.229,0.224,0.225)`. The tokenizer retains at most 24 tokens. It has no order-sensitive language encoder. See architecture lines 109–253 and trainer lines 106–139.

All five VLA provenance records report 11,415,623 parameters, 12 epochs, batch 128, AdamW learning rate 0.0002, weight decay 0.0001, the same corrected train-only class counts `(2794,880,760,1120,600,1068,1160)`, and the same dataset/pretrained hashes. The source trainer selects strict best validation macro recall, earliest tie; all parameters are trainable. There is no photometric augmentation in the frozen loader.

The image-only architecture retains the same ResNet-18 and visual projection but uses head `256 -> 256 -> 6`, no text input/path, and 11,376,198 parameters. All five provenance records report 2,794 unique training images, 707 validation images, 12 epochs, 264 optimizer updates and the same six-class recipe. This differs from the multimodal 8,382 training records and 792 updates; neither the objective nor exposure budget was matched across those historical panels.

### Exact existing fitted-panel records

Values below are existing provenance fields, not newly estimated training outcomes. Times include each historical script's recorded training scope and are not guaranteed future runtimes. Both panels record `NVIDIA H100 NVL MIG 3g.47gb`, CUDA 13.0 and Torch `2.14.0+cu130`.

| Panel / seed | Provenance JSON | Selected epoch | Recorded training wall seconds | Frozen checkpoint SHA-256 |
| --- | --- | ---: | ---: | --- |
| VLA / 42 | [record](../../artifacts/models/vla_planner_multiseed/seed_42/training_provenance.json) | 2 | 311.36274376604706 | `0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6` |
| VLA / 123 | [record](../../artifacts/models/vla_planner_multiseed/seed_123/training_provenance.json) | 3 | 292.188843972981 | `8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347` |
| VLA / 2026 | [record](../../artifacts/models/vla_planner_multiseed/seed_2026/training_provenance.json) | 2 | 191.34218404255807 | `6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98` |
| VLA / 3407 | [record](../../artifacts/models/vla_planner_multiseed/seed_3407/training_provenance.json) | 2 | 213.93306259438396 | `aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5` |
| VLA / 7777 | [record](../../artifacts/models/vla_planner_multiseed/seed_7777/training_provenance.json) | 2 | 165.0401561865583 | `1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22` |
| Image-only / 42 | [record](../../artifacts/models/reviewer_useful_veto_v1/image_only/seed_42/training_provenance.json) | 2 | 138.39968371763825 | `2008b84c084a67d9a6302333ae468a05f7641f15746f3d364ce3f935175687d3` |
| Image-only / 123 | [record](../../artifacts/models/reviewer_useful_veto_v1/image_only/seed_123/training_provenance.json) | 4 | 53.798767562024295 | `9dd3ccbe3d946d97393bd44416e2528fe4a2dfd5a2b48274124edce69e851042` |
| Image-only / 2026 | [record](../../artifacts/models/reviewer_useful_veto_v1/image_only/seed_2026/training_provenance.json) | 2 | 61.3304342366755 | `6c647e4f2578e4c7232d91d774f5f5dfc9c403bfb04f8f6c8760a222d5571915` |
| Image-only / 3407 | [record](../../artifacts/models/reviewer_useful_veto_v1/image_only/seed_3407/training_provenance.json) | 2 | 54.2083934629336 | `2b286adb2c2ab33adce15951596971ae151aea201be9d2e82b45dff939ce0de3` |
| Image-only / 7777 | [record](../../artifacts/models/reviewer_useful_veto_v1/image_only/seed_7777/training_provenance.json) | 2 | 55.76702372543514 | `9d7a4380bb2a89560ca3494d86957942ecc0f4fb691d163d413b02ac5ab389ab` |

Both panels use pretrained hash `f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec`; original record hash `15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82`. Image-only mapping hash is `e623a722b4e9c3bb09b7f2771ef06e90bbd709e49699e1491b54db3752270536`. Source/protocol hashes and deterministic execution settings remain in each linked record.

## 5. Is the matched boundary factorial identifiable and feasible?

**Mechanically feasible as a new, bounded comparison; not an unqualified causal isolation of “supervision alone.”** The repository supports matched snapshot descendants, native RGB capture, saved controller metadata and separate physical labels. A new loader/trainer can use exactly the same record IDs in P0/P1/V0/V1. No implementation or fitting of that scientific pipeline is authorized here.

| Design choice | Recommendation / unavoidable boundary |
| --- | --- |
| D1 data | One new source-disjoint boundary corpus, canonical text only, identical observation records in all four cells; no success filter based on future outcomes |
| Shared network | Preserve the VLA visual encoder, visual projection, text path and fusion through the final 256-dimensional hidden representation |
| P0/P1 output | Retain seven logits with original class IDs `0..6`; active-phase targets remain 3/5 on this corpus; use the frozen two-route adapter |
| V0/V1 output | Replace only final layer with two logits: index 0 `INVALID_CONTINUATION`, index 1 `VALID_CONTINUATION`; argmax, lower-index tie; accept index 1 only; no confidence threshold |
| Capacity disclosure | Shared trunk: 11,413,824 parameters. Seven-class final affine layer: 1,799; binary final layer: 514. Proposed totals: 11,415,623 versus 11,414,338, a difference of 1,285 parameters. These are arithmetic from the frozen count and `(256+1)*classes`, not a model instantiation |
| Initialization | Hash/copy identical per-seed shared initial tensors across cells; use independent declared head RNG stream. Same integer seed alone is insufficient when head dimensions change RNG consumption |
| Optimization | Same eligible record manifest, minibatch order, 12 epochs, batch size 32, update count, optimizer and trainable trunk. Use unweighted cross entropy for D1 in all cells, avoiding target-induced sample weighting differences. With 400 training branch records this is 13 batches per epoch and 156 updates, a design arithmetic count rather than a completed fit. Do not transplant original seven-class count assertions into the boundary loader |
| Augmentation | P1/V1 share the prespecified photometric policy and per-record/epoch draws; P0/V0 use identity. Augmentation RNG must not shift initialization/minibatch/dropout RNG streams |
| Selection | Same 12 checkpoint opportunities, no test use, minimum clean-validation mean unweighted cross-entropy loss under the cell's own target and earliest strict-improvement tie. Target-specific scoring is itself a disclosed semantic difference; fix the supported target set before fitting and halt if required classes are absent. Never select progress models using physical-validity performance |
| Interpretation | Comparison of target supervision **with the necessary output/decision adapter**, under matched data and shared architecture/budget; not a language test, whole-task progress test, safety study or proof that label semantics alone caused any difference |

The unsupported progress classes are especially important: classes 0, 1, 2, 4 and 6 have no positive examples in a B3/B5-only canonical corpus. Cross-entropy still supplies gradients to their logits, but no positive supervision teaches WAIT or the completed-route classes 2/4. P0/P1 may learn boundary identity while accepting physically invalid descendants with the correct phase label. This is the intended test of target relevance, not an unexpected failure of a fully supervised general progress model. The external frozen seven-class gate must remain separately named; it is **not P0**.

Clean-validation loss avoids defining a seven-class macro recall over five absent target classes and provides a continuous selection criterion when a two-supported-phase macro recall saturates. This is a prospective criterion, not a claim about future D validation outcomes. Validation inputs are not photometrically augmented in any D1 cell. D2 retains the original validation macro-recall criterion unchanged.

A same-two-logit P head would map only `{3,5}`, remove the completed-route candidates, and further change authorization semantics. Padding the binary validity head with meaningless classes would manufacture numerical parameter equality without matching the target problem. Neither workaround is recommended. Adding other phases solely to repair this issue would change the proposed corpus and require a separate design amendment.

Incomplete or indeterminate physical labels must not cause V cells to see fewer training examples than P cells. Determine any common eligibility/exclusion manifest once, without using predictions or future outcomes, retain assignment accounting, and apply it identically to all four cells. The draft protocol's missingness gate takes precedence; no model-specific complete-case population is allowed. A missing training or validation target class is an explicit design/collection failure, not permission to resample sources or tune a fallback objective.

The deployment-faithful option comparing old full-progress training against a new validity dataset changes both population and objective. Retain it only as an external reference, not the primary mechanistic estimand. **D2 is necessary** to answer the separate augmentation criticism while preserving the original seven-class dataset, corrected train-only weighting, full command catalog, architecture, five seeds, optimizer, 12 epochs and checkpoint rule. Change only the prespecified augmentation; do not call the narrow D1 progress model a deployed-gate replica.

## 6. Stronger image-only evidence: what is already reusable?

Audit sources: [sealed panel](../../artifacts/research/useful_veto_image_only_panel.json), [held-out evaluation](../../artifacts/research/useful_veto_image_only_heldout.json), [evaluation script](../../scripts/evaluate_useful_veto_image_only_panel.py), [A publication data](../../artifacts/research/reviewer_useful_veto_recovery_v1/publication_data.json), [A combined manifest](../../artifacts/research/reviewer_useful_veto_recovery_v1/combined_manifest.json), and five `inference/image_only_{seed}.json` files under that A namespace.

| Requested question | Existing saved evidence | What can be reused now / what remains unauthorized |
| --- | --- | --- |
| Original held-out progress classification | Five sealed models; validation/test confusion matrices, per-trajectory metrics, and ordered individual predictions keyed to split manifests | Existing reported metrics are reusable without inference. This is 555 unique original-test images from four represented trajectories, not the fresh 8001-series population |
| Fresh progress classification | Fresh VLA results exist, but the image-only held-out report evaluates only original validation/test splits | No saved fresh image-only prediction panel was found in the audited artifacts. Frozen models could be evaluated without retraining after separate inference approval; not in this phase |
| Canonical-runtime-command subset comparison | Image-only predictions can be joined to original source-image records; VLA original/fresh reports retain aggregate/per-trajectory metrics, not a complete ordered canonical-text per-image prediction table | A prespecified subset/rejoin may reuse saved image-only predictions later, but computing new subset metrics is new outcome analysis and is not done here. Aggregate VLA full-task accuracy spans catalog phrases and is not an exact `Set the table.` paired comparison; missing exact VLA predictions require authorized inference |
| Experiment-A boundary behavior | Five image-only prediction files contain annotation/state/image/checkpoint hashes, predicted phase, legal set, eligible/latest IDs, acceptance, route and timing | Directly reusable saved decisions and already reported boundary counts; no retraining or inference needed. Preserve three technical-missing slots, withheld primary inference, separate B3/B5 populations and observability limits |
| Authorization decisions | A records already contain routes; five-model image-only study summary also records B5 phase-4/phase-5 differences that do not change acceptance | Reuse saved route records. Do not infer routes from generic phase accuracy, and do not generalize A records into a six-boundary image-only closed-loop rollout |
| New D source-disjoint boundary or contrast-response behavior | No D states or predictions exist | Existing image-only checkpoints can serve as fixed external references without retraining, but all D inference remains separately unauthorized |

Original image-only held-out evaluation is FP32 without autocast; A runtime inference uses the separately frozen CUDA BF16 convention. Keep precision and timing scopes visible. Image-only runtime authorization overhead is included in A timing, so those latencies are not an architecture-only speed comparison.

Already reported A behavior is identical in authorization for the VLA/image-only panels: each accepts all observed valid and invalid states. This is an existing descriptive result, not equivalence or proof that text cannot ever help. The historical image-only objective, sample multiplicity, update count and architecture differ. The constant phase-6 canonical-text control is **non-fitted**, not a trained text-only network.

**Recommendation B:** language has no demonstrated added value for the fixed-command deployment, and the later manuscript should narrow its framing accordingly. Constant `Set the table.` is retained in D1 only to match the existing architecture. D1 cannot establish language utility. A proper trained, objective/budget-matched language ablation would be needed for an affirmative language-contribution claim, but is not necessary to retain this narrower claim and is not authorized automatically.

## 7. Prospective implementation and audit checks

Before any future execution approval, the D protocol must fix record identities/splits, label construction, target sets, checkpoint rule, augmentation/RNG mapping and output adapters. Pure tests can check a synthetic sequence `1,1,2,3,5,5`, legal sets and routes; they cannot establish that new scientific data obey the assumed physical labels.

Required static/pure checks include: no privileged network fields; canonical text equality; original phase IDs preserved; no assignment-to-validity shortcut; source/sham/disturbance ancestry confined to one split; identical eligible-record manifests in all cells; exactly five declared fitting seeds per cell; shared-trunk initialization contract; absent/indeterminate labels retained in accounting; no model chosen by D outcomes; binary routes marked not applicable; and no scientific model/simulator import in validation code.

Remaining interpretive limits must survive later writing: original rule-development ordering before all exploratory development is unresolved; a seven-node DAG is not seven gate calls; the largest completed numeric phase is schedule-specific, not a general DAG frontier; current physical truth, structural authorization and eventual operational utility remain separate; and single-frame B5 monitoring cannot identify unavailable contact history merely because binary labels exist.
