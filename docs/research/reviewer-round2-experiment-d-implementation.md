# Experiment D: implementation and non-study commissioning record

## Status and authority

Current handoff: **BLOCKED_COMMISSIONING_NOT_EXECUTION_READY**. The collector passed 12/12 non-study workers and all 169 pure/synthetic tests passed. Model commissioning then exited before fitting or inference because its fixture exporter used a relative path with `relative_to(absolute ROOT)`. The attempt and frozen sources are preserved; no repair or retry was performed, and D2 commissioning was not started. The final READY V1 protocol has therefore **not** been created. The archival freeze is `eval/research/reviewer_round2_d_blocked_source_freeze_v1.json`; the blocked verification record is `artifacts/research/reviewer_round2_experiment_d_preexecution_verification.json`.

Implementation basis: research commit `0fe3dedf446e3175a6bf484730be5427989383be`, “Design reviewer-driven supervision robustness study.” The author subsequently approved implementation, pure testing, and separately identified non-study commissioning. This document records executable contracts; it is not an Experiment D results report and does not authorize scientific execution.

No scientific D1 source collection, D1/D2 fitting, boundary inference, D2 closed-loop evaluation, or scientific outcome analysis is part of this phase. Experiment A, Experiment B, earlier protocols/results, the approved D design package, and paper sources remain historical evidence. No Experiment C or second-task execution is introduced.

The planned final protocol, `eval/research/reviewer_round2_experiment_d_protocol_v1.yaml`, will bind source hashes, assets, runtime versions, original model/data bindings, populations, output namespaces, and execution flags only after commissioning passes. It is absent at this blocked handoff. This implementation note does not invent future checkpoint hashes. Even a later `READY_FOR_AUTHOR_EXECUTION_REVIEW` protocol would not be execution authority: all five scientific flags remain false in this phase.

## Implemented components

Paths below are repository-relative. Every listed implementation component is new; historical scientific mechanics are reused without editing their source or allowlists.

| Component | Implementation | Contract |
| --- | --- | --- |
| Authority and durable publication | `src/mise/reviewer_round2_d_authority.py` | Separate scientific/non-study authorities; exact source/asset/version/audit checks; canonical paths; exclusive, fsynced JSON publication; parent claim and completion verification. |
| Refreshed pre-execution seed audit | `scripts/audit_reviewer_round2_d_preexecution_seeds.py` | Current committed filenames and reachable historical text/configuration blobs; safe JSON/YAML parsing; exact approved design reservations distinguished from previous scientific use. |
| D1 physical adapter | `scripts/reviewer_round2_d_collection.py` | Frozen A state serialization/intervention/scorer reuse; full-state restore checks; exact per-tick actuation; source and branch provenance; separate continuation vault. |
| D1 parent/worker | `scripts/collect_reviewer_round2_d1.py` | One canonical exclusive source claim; fresh worker; bounded lifecycle; close before completion publication; reaped normal exit verification; no retry/replacement. |
| Stage-specific observation sealer | `scripts/seal_reviewer_round2_d_data.py` | Fixed source accounting, source-file hashes, image/lineage leakage checks, and separate training/validation versus final-test manifests. |
| D model implementation | `src/mise/learning/reviewer_round2_d_models.py` | Shared D1 initialization/readouts, frozen augmentation, guarded loaders, exact training budgets, checkpoint selection, runtime and boundary inference. |
| D1 and D2 training entry points | `scripts/train_reviewer_round2_d1.py`; `scripts/train_reviewer_round2_d2_augmented.py` | Explicit authority, canonical fit namespaces, common D1 eligibility mask, unchanged historical D2 train/validation record population. |
| Selected-model seal | `scripts/seal_reviewer_round2_d_models.py` | Seal all 20 D1 and five augmented D2 fits with checkpoint/provenance hashes; no best-fit selection or test-driven reselection. |
| Boundary inference | `scripts/infer_reviewer_round2_d_boundary.py` | Five fixed contrast factors on native boundary RGB; model/checkpoint/image/manifest binding; no training or physical continuation. |
| D2 deployed comparator | `scripts/run_reviewer_round2_d2_closed_loop.py` | Frozen contrast executor, original/augmented five-fit panels, gate-only image changes, unchanged controller input and evaluator. |
| Lifecycle reconciliation and estimators | `src/mise/reviewer_round2_d_analysis.py`; `scripts/reconcile_reviewer_round2_d.py`; `scripts/analyze_reviewer_round2_d.py` | Assigned-source accounting, unknown/missing/integrity gates, fixed-panel estimators, cluster resampling and explicitly descriptive D3 projection. |
| Blind annotation | `src/mise/reviewer_round2_d_annotations.py`; `scripts/annotate_reviewer_round2_d.py` | Whitelisted native-RGB export, separate private identity map, two independent human responses and blinded adjudication. |
| Existing-log transcription | `scripts/audit_reviewer_round2_d_boundaries.py` | Hash-bound reconstruction of an already saved clean six-boundary example; no new inference or experiment. |
| Non-study commissioning | `scripts/prepare_reviewer_round2_d_commissioning.py`; `scripts/commission_reviewer_round2_d_physics.py`; `scripts/commission_reviewer_round2_d_models.py` | Stage-specific authority preparation, serial operational workers and generated RGB training/inference fixtures; no scientific conclusions. |
| Final metadata verification | `scripts/verify_reviewer_round2_d_preexecution.py` | Review-only flags; hash/version/stage-authority consistency; passed pure tests; all non-study worker lifecycles and synthetic fits; absent scientific roots; historical preservation; optional artifact-inventory verification. |
| Operational proof and inventory preparation | `scripts/prepare_reviewer_round2_d_provenance.py` | Hash-bound saved non-study trajectory-comparison evidence and narrow static source checks; commissioning payload inventory distinguishes small commit-bound evidence from local-only hash-bound snapshots/checkpoints. No replay, snapshot load or outcome aggregation. |

Pure contracts are covered by the seed, collection, model, sealer, analysis, model-registry and final-verifier test files, alongside the preserved design tests. The final-verifier tests construct only temporary synthetic metadata and fake checkpoint bytes, not real models or outcomes. Test passes are implementation evidence, not scientific effects.

## Refreshed seed provenance and fixed populations

The refreshed audit artifacts are `artifacts/research/reviewer_round2_experiment_d_preexecution_seed_audit.json` and `eval/research/reviewer_round2_d_nonstudy_seed_reservation.json`. The audit at the approved base inspected 101 reachable commits, 12,370 current committed filenames, and 7,964 unique historical text/configuration blobs totaling 495,314,843 bytes. Structured coverage included 6,338 JSON, 38 YAML and four YML blobs; the saved audit reports no parse errors or unresolved prior-use collisions for the candidate scientific/non-study identities.

Only exact path-and-Git-blob matches among the 12 approved D design files are treated as design reservations rather than previous execution. Naming a later file “D” does not exempt a collision. The audit cannot prove absence from unavailable external or deleted/uncommitted history. It neither opens nor hashes the six unrelated protected local files identified by the author.

| Population | IDs | Assigned size | Role |
| --- | --- | --- | --- |
| D1 training | 14001–14100 | 100 sources; at most 400 branch records | Common four-cell fitting population. |
| D1 validation | 14101–14130 | 30 sources; at most 120 branch records | Clean checkpoint selection only. |
| D1 final test | 14131–14180 | 50 sources; at most 200 branch records | Later sealed observation/annotation/inference and one continuation per generated branch. |
| D1 unused capacity | 14181–14200 | 20 unassigned IDs | Not replacements or an adaptive expansion. |
| D2 closed loop | 15001–15030 | 30 environment seeds; 900 assigned episodes | Matched original/augmented panels. |
| D2 unused capacity | 15031–15050 | 20 unassigned IDs | Not replacements or an adaptive expansion. |
| Non-study collection | 1000001–1000012 | 12 worker identities | Operational source/snapshot/intervention/lifecycle commissioning only. |
| Non-study D2 | 1000013–1000018 | Six worker identities | One original and one fixture-trained augmented panel over three contrasts. |
| Synthetic model sources | 1000019–1000022 | Four identities | Generated RGB fixtures; no environment construction. |

Every D1 source has four assigned slots: B3 sham, B3 disturbance, B5 sham, and B5 disturbance. At most 720 branch observations arise from 180 sources; saved pre-intervention source images are provenance, not additional training examples. A failed source does not authorize another seed. Fitting seeds are the fixed panel `[42, 123, 2026, 3407, 7777]`, distinct in role from environment/source IDs.

## Two-stage data flow and test-access barrier

The implementation preserves the prospective order, rather than requiring early final-test collection:

1. After a later explicit scientific approval, collect the assigned 100 training and 30 validation sources into `data/reviewer_round2_experiment_d_v1/sources/source_{seed}`. Each worker uses its fixed split and canonical claim directory.
2. Run the collection-authorized sealer with `--stage train_validation`. It opens only those 130 source attempts and publishes `data/reviewer_round2_experiment_d_v1/manifests/train_validation/records.json` plus `seal_audit.json`. The manifest accounts for exactly 520 slots, including terminal missing/unreached records.
3. Train the 20 D1 models on the same sealed eligibility mask and the five D2 augmented models on the immutable original training/validation records. These are future scientific fits, not commissioning fits.
4. Seal all 25 selected checkpoints and their complete training provenance in `artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json`. The registry must be committed unchanged before final-test access. The authority guard verifies the complete registry and the bound checkpoint/provenance bytes; it does not authorize a 24-of-25 panel or a selected “best” fitting seed.
5. Only then collect the 50 assigned final-test sources. Their branch continuations execute once during collection and are stored separately from the boundary records.
6. Run the sealer with `--stage final_test`. It opens those 50 sources and the earlier sealed training/validation metadata and identity registry, not training outcomes or continuation files. It publishes the separate `.../manifests/final_test/records.json` and `seal_audit.json` for exactly 200 assigned slots.
7. Later authorized boundary inference, blind annotation, D2 deployment and analysis consume their own bound artifacts. Trainers reject final-test partitions and never read the continuation vault.

The sealer's first source-related operation follows `authorize("collection", ...)`. Scientific preparation/review flags cannot pass this guard. Each stage has a single canonical exclusive output directory; existing or partially published outputs cannot be overwritten by an alternative reseal.

For every source, sealing checks the exclusive no-retry claim, source identity, protocol digest, terminal reaped parent, successful normal exit for completed records, completion digest, result digest, environment-close flag, all four assigned slots, and recorded branch-close checks. It binds source traces, pre-intervention snapshots, source RGB, branch RGB, and pre-continuation physical records. Snapshots are streamed for hashing only, never unpickled by the sealer or trainer.

Native file hashes, decoded 256×256 RGB hashes and bilinear-resized 128×128 RGB hashes are checked independently. Source IDs, source trajectories, snapshot identities, descendant identities and all three image representations must be disjoint across splits. The final-test stage compares its identities with the previously sealed training/validation registry without exposing test records to a trainer.

An unattempted source or a source without terminal parent accounting blocks sealing. A terminal technical failure contributes four explicit `TECHNICAL_MISSING` records, never available-case deletion. `BOUNDARY_UNREACHED` remains explicit. Neither state receives an invented image, validity label, prediction or success outcome. `INTEGRITY_FAILURE` is a global stop, not an eligibility exclusion. Generated indeterminate physical states and missing/unreached states are excluded by one identically sealed training/validation mask for all four cells; the full assigned accounting remains retained.

## D1 physical generation and lifecycle

The D adapter reuses the immutable A physical scorer, snapshot serializer and intervention mechanics. It does not change A's seed allowlist, infer physical validity from intervention assignment, or relabel a failed disturbance as a successful fault. Physical truth is sealed before any branch continuation, and the sealer checks faithful transcription of the frozen scorer's category and failed predicates.

At B3, disturbance applies −1 N generalized drawer force for 30 control ticks, clears it, and advances 15 settling ticks. Sham uses the saved actuator vector and zero external drawer force for the same 45 ticks. At B5, disturbance sets actuator index 11 to the absolute target **+0.22 rad**, held on every one of the 6+9 ticks; it does not add +0.22 to the saved command. B5 sham retains the saved actuator vector for the same 15 ticks. Actual per-tick vectors and forces are checked and archived.

Restoration checks full controller/evaluator/environment aliasing, complete recorded state equality and native RGB equality. It does not reconstruct a fresh source, teleport objects, overwrite object qpos/qvel, reset clocks, reset budgets, or fabricate certificates. Sham and disturbance branches have matched start/end clocks. Deterministic motor execution, camera-guided perception, verification, bounded recovery and the independent physical evaluator retain separate roles.

The worker closes source/restored environments before publishing a successful result and completion marker. The parent reaps the worker and verifies identities, result bytes and cleanup before publishing parent completion evidence. Constructor/restore failures attempt partial-session cleanup; errors, deadline archives and partial outputs are retained. A wall deadline is technical missingness, not a physical failure. No favorable-outcome retry or replacement is permitted.

Only final-test branches continue past their sealed observation for D3. Saved continuation metadata include task/controller/independent success, recovery increments, control-step and simulation-time increments, termination reason, and a full trace artifact with its hash. These records remain in the source's separate `sealed_outcomes` namespace and do not enter either observation-training manifest. A duplicated continuation used for non-study trajectory-equivalence commissioning is an operational check, not another scientific sample.

## D1 model contrast: supervision target plus required output/readout bundle

The four cells are P0 (progress, no augmentation), P1 (progress, augmentation), V0 (validity, no augmentation), and V1 (validity, augmentation). Each uses the same frozen image/text feature design, canonical task command, assigned training/validation states, optimizer budget and fitting-seed panel. Inputs to the learned network are image and text only; controller metadata is used separately by the progress authorization readout.

For each fitting seed, one shared initialization is copied across the four models. Shared feature tensors and batch-normalization buffers are checked by named tensor hashes. P0/P1 have identical seven-logit head initialization; V0/V1 have identical two-logit head initialization. Head streams, batch order, photometric draws and D1 dropout streams are explicitly separated. Shared tensors do not imply identical heads across supervision targets.

The seven-logit progress model retains outputs 0–6, but positive training targets in this boundary corpus are only active phases 3 and 5. Invalid physical states still retain their active-phase progress target. There is no logit masking, invented WAIT supervision, remapping of invalid examples to WAIT, or post-hoc threshold search. Progress authorization accepts the eligible phase or the latest completed phase in 1–6: legal sets `[2, 3]` at B3 and `[4, 5]` at B5. Completed monitor/DAG IDs outside those task phases do not create extra legal outputs.

The two-logit validity model targets invalid/valid continuation and accepts only predicted valid continuation. Its readout has no fabricated progress phase or legal-set route. The progress model has 11,415,623 parameters and the validity model 11,414,338, reflecting a 1,285-parameter final-head difference. Accordingly, D1 estimates **SUPERVISION TARGET + REQUIRED OUTPUT/READOUT BUNDLE**, not a label-only causal effect with an identical classifier/readout. This confound remains explicit throughout interpretation.

D1 training is 12 epochs, batch size 32, AdamW learning rate 0.0002 and weight decay 0.0001, cosine schedule to zero, unweighted cross-entropy, global gradient clipping at 1.0 and dropout 0.1. No resampling, class weighting or adaptive epoch extension is added. Full 400-state training support gives 156 optimizer updates; shared exclusions reduce the number mechanically as `12 × ceil(eligible_train_records / 32)`, never through an outcome-conditioned stopping rule. Both progress targets and both validity classes must remain represented in each eligible training and validation split.

Checkpoint selection uses the earliest strict minimum clean validation mean unweighted cross-entropy. All 12 epochs run. Improving epoch checkpoints and the byte-identical selected checkpoint are preserved with plans, epoch records, runtime versions, initialization tensors, data bindings and completion/failure provenance. Scientific training requires CUDA BF16 and the registered deterministic settings; there is no silent CPU/dtype fallback.

## Frozen photometric augmentation and D2 training

The policy is `mise-D-photo-v1`: application probability 0.8; brightness sampled uniformly from [0.8, 1.2], contrast from [0.7, 1.3], and saturation from [0.8, 1.2]; the three operations are shuffled. A dedicated `random.Random` instance is seeded from the first eight big-endian SHA-256 bytes of the UTF-8 string `mise-D-photo-v1|fit_seed|epoch|sealed_decoded_image_sha256`. Draws depend on the original decoded image, not command variants, labels, worker scheduling or model predictions.

The same image receives the same draw in P1/V1 for a given fitting seed and epoch; command variants of one original D2 image share that draw. Operations apply to native 256×256 RGB before bilinear resize to 128×128 and ImageNet mean/standard-deviation normalization. P0/V0 and all validation images remain unaugmented. There are no crops, flips, rotations, warps, geometric changes, hidden-state inputs or adaptive photometric strengths.

D2 trains five new `D2_augmented` models only. Original model fits are reused, never retrained. The original `data/vla_planner_v1/records.jsonl` digest is `15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82`; the train/validation split, original labels and commands, architecture, initialization/module order and corrected train-only class weights are preserved. The 8,382 training records have class counts `[2794, 880, 760, 1120, 600, 1068, 1160]`. D2 uses 12 epochs, batch size 128, 792 optimizer updates, and the historical earliest strict best validation macro-recall selection. The controlled training change is the registered photometric policy. Original dataset metadata are provenance only, not an input to checkpoint selection.

Five original checkpoint paths follow `artifacts/models/vla_planner_multiseed/seed_{fit_seed}/checkpoint.pt`; their actual file digests were statically rechecked against `eval/research/useful_veto_protocol_final.yaml` and `eval/research/vla_ood_protocol.yaml`. The final D protocol binds these unchanged original comparators and the original data descriptors. No checkpoint payload is loaded merely to perform this provenance verification.

## Boundary response, D2 deployment and registry integration

Boundary response uses factors `[1.0, 0.8, 0.5, 0.375, 0.25]` applied to native RGB before frozen preprocessing. At most 200 final-test observations × 30 models (20 D1, five original VLA, five augmented D2) × five factors produces the 30,000-call core planning bound. An optional five-model frozen image-only diagnostic panel would add at most 5,000 calls, but is not another fitted panel or a prerequisite for the primary contrast. No scientific inference has run in this implementation phase.

D2 fixes 30 environment seeds × five fitting seeds × two panels × three factors `[1.0, 0.5, 0.25]` = 900 assigned episodes. The metadata queue is ascending environment seed, then the declared fitting-seed order, then original/augmented panel, then contrast. The runner delegates to the immutable deployed contrast executor and original task/evaluation configuration. Only gate RGB is transformed. It verifies that raw controller/gate inputs remain unchanged and disjoint, preserves the 7,500-step budget, and publishes results only after frozen executor cleanup.

The D2 runner's `selected_scientific_model` resolves the future augmented comparator from the same canonical 25-fit model-selection seal already checked by the authority guard: exactly one `cell="D2_augmented"` row for each requested fitting seed, using its `checkpoint_path` and `checkpoint_sha256`. Original comparators use the separately frozen `original_model_registry` and the five known original checkpoint hashes. The runner does not require a second independent ad hoc `d2_frozen_model_registry`, avoiding an inconsistent producer/consumer mapping. Final source freezing and pure integration tests bind this alignment; no scientific registry or model is created by this static review.

## Analysis and human-observability gates

The analysis implementation is pure, with guarded file-reading entry points; current tests use synthetic records only. Scientific bundles require committed input seals. Boundary predictions are joined by exact manifest/model/image/source identities. D2 completion/episode/parent artifacts are validated before outcomes can be treated as observed. Incomplete predictions, indeterminate physical truth, unobserved endpoints and global integrity failures are not converted into favorable denominator exclusions.

The primary D1 contrast remains clean B3 current-image-observable paired balanced monitoring accuracy, V0 minus P0, averaged over the fixed five-fit panel. It requires the assigned B3 accounting, complete annotations and fixed-panel predictions, a valid sham paired with an invalid-target-loss drawer disturbance, and at least 30 qualifying source pairs. B5, history-dependent, hidden/privileged and undetermined strata remain separate. Five fitting seeds are not five independent environment populations.

The registered source-cluster bootstrap draws from the assigned source population, 10,000 times with seed 271828; intervals use nominal 95% pointwise linear percentiles. Undefined or zero-empirical-variation replicates do not manufacture an informative interval. D2 uses environment-seed clusters and matched original/augmented outcomes, with unknown pairs blocking the paired estimate. No equivalence, universal reliability, learned motor-control or general-purpose VLM conclusion follows from these estimators.

The annotation exporter gives raters only nonsemantic keyed IDs, native RGB and approved boundary definitions. Source seed, sham/disturbance assignment, physical labels, model decisions, future outcomes and the private mapping are excluded. Two distinct independently blinded humans are required, with a separately declared blinded adjudicator for disagreements; original responses and adjudication are retained. AI-only labels and author guesses do not resolve staffing. Until real staffing is confirmed, the primary remains `OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED`.

D3 is explicitly a one-shot authorization projection followed by a schedule-only suffix, not an executed repeatedly gated policy. Accepted-continuation projection requires a hash-bound trajectory-equivalence proof; a proof must establish unchanged actions, physics, clock, evaluator and absence of later model calls. No safety metric, utility-weighted score, imputed stopped-task success or zero-cost inference assumption is introduced.

## Non-study validation completion block

The ledger below reports the preserved operational state, including the blocking failed attempt. Commissioning measurements are not scientific D1/D2 effects and are not used to select interventions, augmentations, checkpoints or scientific source IDs.

| Verification item | Artifact/status to be filled from recorded evidence |
| --- | --- |
| Final protocol path, status and all five false scientific flags | READY V1 not created; archival freeze `BLOCKED_COMMISSIONING_NOT_EXECUTION_READY`, all five flags false. |
| Current source/asset/runtime preservation | Bound by the blocked source freeze and blocked verification record; no historical tracked changes. This is not an all-stage PASS. |
| Pure tests | `scripts/test_reviewer_round2_d_preexecution.py`: 169/169 PASS in nine isolated suites; `pure_tests_final.json`. |
| Collection workers | 12/12 normal reaped exits and verified close-before-publication; 40 generated and eight deliberately unreached assigned branch slots. |
| Snapshot/timing/continuation checks | 40 restore/RGB/per-tick intervention checks; four twin-continuation comparisons passed; 12 schedule continuations recorded; 56 environments closed. |
| Model paths | FAILED before fit/inference: relative fixture-output path cannot be made relative to absolute ROOT. Zero fits and zero inference calls; initialization loop completion is not durably attested. |
| D2 workers | NOT STARTED; requires successful model commissioning. No scientific D2 queue was executed. |
| Runtime/storage | Collection 825.921 s; failed-model wall time not durably recorded. Archival inventory binds retained bytes; peak usage and off-host backup not measured. |
| D2 registry integration | Producer/consumer alignment implemented and five pure mapping tests passed; native deployment commissioning remains unverified. |
| Human staffing | `OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED` unless explicit human staffing evidence is supplied. |
| Scientific execution during this phase | Prohibited: no scientific collection, fitting, inference, D2 execution or scientific outcome analysis. |

The handoff stops at a blocked implementation archive, not an execution-ready package. Author direction is requested before normalizing the fixture output path and freezing a new non-study attempt. The already passed 12 collection workers must not be rerun; scientific authority remains absent.
