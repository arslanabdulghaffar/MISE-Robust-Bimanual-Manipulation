# Useful-veto comparator design: commissioning, not study outcomes

Baseline: `ce3fbcf` ("Plan major scientific revision from independent review").
This design supersedes the contradictory-target image-only proposal in the
unchanged [draft protocol](../../eval/research/useful_veto_protocol_draft.yaml).
No model was trained or evaluated for this document. No commissioning or study
image is used to select a comparator, target, hyperparameter, or checkpoint.
The existing training-data audit is a provenance/target-consistency check, not
an efficacy result or a new physical-validity annotation exercise.

## 1. What the source labels actually mean

The original [dataset builder](../../scripts/build_vla_planner_dataset.py) reads
`task.step_id` from success-conditioned source demonstrations, samples every
tenth observation, and emits three records for each image: a full-task command
with label `p`, a matching phase-specific command with label `p`, and an
incompatible command with label `0` (WAIT). All three retain `source_phase=p`.
The WAIT target is induced by the requested text, not proof that the depicted
physical state is invalid. The source phase is the controller's active phase;
it is not independently certified completion or binary continuation validity.

Thus `(p, p, 0)` is a coherent *multimodal command-compatibility* target set but
not a coherent image-only target set. The corrected image-only reference keeps
one image once and assigns the single source `task.step_id` phase in `1..6`.
It removes the text-induced WAIT target without deleting the underlying frame.
It does not relabel phases as "safe", "valid", "completed", or "next skill".

## 2. Exhaustive unique-image table and conflict audit

The [CSV mapping](../../artifacts/research/useful_veto_unique_image_targets.csv)
contains one row for **every** unique image, not a selected sample. Columns give
the image path, source trajectory, split, seed, frame, physical-phase annotation
with its active-controller-phase caveat, all three original commands, all three
original multimodal labels, original kinds and record-line numbers, and the
chosen image-only target. It also records file, decoded-RGB, and resized-128-RGB
hashes. The [audit JSON](../../artifacts/research/useful_veto_comparator_audit.json)
binds the mapping to the original records, metadata, source manifest, and each
source archive's exact `task.step_id.npy` member. Those member hashes are not
misrepresented as whole-archive hashes or a reconstruction of source RGB.

The [audit implementation](../../scripts/audit_useful_veto_comparators.py):

1. Requires one full-task, matching-skill, and blocked-skill record per image,
   one source frame, and one source phase; verifies each original label.
2. Preserves each source trajectory's train/validation/test assignment and
   verifies it against the original source manifest.
3. Reads the actual archived `task.step_id` arrays and verifies every selected
   frame/phase and the complete stride-selected frame set.
4. Tests identity across different image filenames using decoded RGB and
   bilinear-resized 128-pixel RGB, not filenames alone. It rejects conflicting
   phase labels or identical pixels spanning splits.
5. Refuses to overwrite an audit or mapping output, and exits unsuccessfully
   without emitting a training mapping if semantic conflicts are found.

The exhaustive audit passed: 12,168 original records form 4,056 unique images
with 23 distinct command strings. Each of the 4,056 images has the original
text-induced `(p,p,0)` target ambiguity and a single verified source phase.
There are **zero remaining source-phase conflicts**, zero different-path exact
decoded-RGB duplicates, zero resized-128-RGB duplicates, and zero split leaks.

| Original split | Source trajectories represented | Unique images / new targets | Phase counts, ordered 1–6 |
|---|---:|---:|---|
| Train | 20 | 2,794 | 440, 380, 560, 300, 534, 580 |
| Validation | 5 | 707 | 110, 95, 140, 75, 142, 145 |
| Test | 4 | 555 | 88, 76, 112, 60, 103, 116 |
| Total | 29 | 4,056 | 638, 551, 812, 435, 779, 841 |

The original five-trajectory test allocation contains one failed source
demonstration, `test-62001`, absent from the success-conditioned VLA examples;
this audit does not silently add or replace it. All unique images retain their
original trajectory split. No new examples, resplit, intervention labels, or
study images are added. The CSV SHA-256 is
`e623a722b4e9c3bb09b7f2771ef06e90bbd709e49699e1491b54db3752270536`.
Frozen input hashes match the original protocol:

- Records: `15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82`.
- Metadata: `41d004c068d78905ab3c8cf222205915a1da69962df5bb69f5aba6f7c2558e91`.
- Source manifest: `8a33bb7700855cfce8937ef9aac378b754cab01355bbb71fb2de11e49d7764a9`.

Near-duplicate appearance is not equivalent to exact byte-identical pixels;
the audit does not claim to establish observability or separate visually
ambiguous controller states. Phase-supervision bias and success conditioning
remain limitations even after the exact-target contradiction is removed.

## 3. Image-only reference: corrected and precisely specified

This is a **task-aligned vision-only active-phase reference**, not a strict
same-objective modality ablation. The original multimodal models were trained
on seven-class command compatibility and three records per image. The corrected
reference has six physical-phase annotations and one record per unique image.
Any difference therefore includes objective and sampling changes as well as
modality. It cannot alone prove that language helps or hurts monitoring.

| Component | Defined implementation contract for future authorized fits |
|---|---|
| Input | Original overhead RGB only; no command, elapsed time, frame index, phase ID, completed IDs, privileged state, or validity label enters the network |
| Target | CSV `chosen_image_only_target` in `1..6`, encoded as class indices `0..5`; decode argmax by adding 1 |
| Architecture | ImageNet-1K V1 ResNet-18 visual backbone, globally pooled 512-vector; Linear(512,256), GELU, LayerNorm(256); head Linear(256,256), GELU, Dropout(0.1), LayerNorm(256), Linear(256,6) |
| Training | Fine-tune all weights; no text branch and no all-zero substitute text input |
| Preprocessing | RGB; PIL bilinear resize to 128×128; float32 `/255`; ImageNet means `(0.485,0.456,0.406)` and SDs `(0.229,0.224,0.225)`; no augmentation |
| Split | Exact original trajectory split through the verified CSV; one record per image |
| Fit seeds | `42, 123, 2026, 3407, 7777`; retain all five, no best-seed selection |
| Optimizer | AdamW, learning rate `0.0002`, weight decay `0.0001`, default betas `(0.9,0.999)` and epsilon `1e-8`; fused on CUDA; cosine annealing (`T_max=12`, `eta_min=0`) stepped after each epoch; batch size 128; no dropped final batch |
| Numerical execution | Training uses CUDA BF16 autocast as in the original trainer; full-precision master parameters; gradient global-norm clipping at `1.0`; no gradient scaler or gradient accumulation; validation runs in eval mode without autocast, matching original checkpoint selection |
| Data loading | Two workers; train shuffled with generator seed equal to fit seed; validation not shuffled with generator seed fit seed+1; pinned memory on CUDA; seed each worker from `torch.initial_seed() % 2**32` |
| Loss | Six-class cross entropy with inverse TRAIN-only phase counts, normalized to mean weight 1; no WAIT class or missing-class pseudocount |
| Determinism | Python, NumPy, Torch, CUDA seeds; deterministic Torch algorithms; cuDNN deterministic on, benchmark off; cuBLAS `:4096:8`; seeded loader generator and workers as in the corrected original trainer |
| Selection | Maximum validation macro recall over the six phase classes; strict improvement only, earliest epoch on ties; no test/commissioning/study result selects a checkpoint |
| Reporting | Hash source mapping, implementation, pretrained weights, environment, configuration and chosen checkpoint; record class counts, optimizer steps, all 12 epochs and selection epoch |

Training counts, independently recomputed from the original train records,
are phases `1..6 = (440, 380, 560, 300, 534, 580)`, total 2,794 unique images.
The six loss weights are proportional to their reciprocals. This is 22 batches
per epoch, 264 optimizer updates at 12 epochs. The original multimodal recipe
used 8,382 train records (66 batches/epoch); the corrected reference does **not**
claim matched optimizer-update count or identical supervision exposure.
The pretrained weight SHA-256 must be
`f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec`,
matching the [frozen original recipe](../../eval/research/vla_reproducibility_five_seed_protocol.yaml).
The guarded implementation verifies train counts before fitting. CPU-only
fitting is not silently interchangeable with this CUDA recipe; a hardware or
precision change requires a recorded pre-training amendment.

Authorization is unchanged: accept if predicted phase equals the current
registered phase or the largest completed execution-phase ID in `1..6`.
At nominal boundary 3 the accepted classes are `{2,3}`; at boundary 5 they are
`{4,5}`. These sets follow the actual saved controller bookkeeping; the harness
must reject a state that does not match its intended boundary contract rather
than silently substituting the nominal set. A six-class phase model can reject
by predicting another phase; it has no learned WAIT head. No confidence cutoff,
calibration, validity fine-tuning, or model-output-based parameter selection is
introduced. This remains zero-shot use of phase supervision for monitoring.
Future inference must use eval/inference mode, native saved gate RGB without a
new JPEG encoding step, the same deterministic 128-pixel preprocessing, and
the original runtime's CUDA BF16 autocast/float32 softmax convention; dropout
is disabled. Save logits/classes/decisions only after separate study inference
authorization. These execution details are a specification, not an inference
run or a claim that the tensor/hardware path has been smoke-tested.

The [guarded trainer](../../scripts/train_useful_veto_image_only.py) and
[six-class model/runtime](../../src/mise/learning/useful_veto_image_only.py)
implement this contract without executing a fit. Torch imports and model
construction occur only after the appropriate protocol authorization **and**
explicit caller acknowledgment. Pretrained weights must be local and
SHA-verified; there is no download path. Runtime takes only `predict(image)`.
Checkpoint metadata binds the six-class mapping, recipe, fit seed, epoch and
training provenance. Outputs use exclusive creation; selection preserves
immutable improving-epoch checkpoints and creates the final checkpoint once.

All 12 [pure/mock implementation tests](../../tests/test_useful_veto_image_only_contract.py)
passed, including the actual frozen CSV, unchanged gate rule, split/count
checks, authorization revocation, disabled current protocol and exclusive
checkpoint writing. No Torch import, model initialization, forward pass or fit
was performed by these tests. Tensor/CUDA execution is untested and must be
preflighted under separate authorization before fitting, without study images
or outcomes. A committed configuration/environment/pretrained-weight freeze
and explicit training authorization are still required. Passing the mapping
audit or implementation tests is not permission to train.

## 4. Text-only choice B: constant canonical-text runtime control

The runtime command is always exactly **"Set the table."**. Text alone contains
no branch- or boundary-state information. We choose user option **B**, a
constant canonical-text runtime negative control, not a newly trained
command-compatibility network and not a learned physical-phase monitor.

Define its constant output by a transparent training-only prior: select the
modal target among deduplicated TRAIN images, breaking ties by the lowest
numeric phase. The specified dataset yields phase **6**, count 580/2,794. No
model logits are invented. This is an analytical constant classifier, not a
trained neural text-only ablation; the paper must call it the
**canonical-text constant control**. The canonical string is the only allowed
input; a different command is outside this control's frozen interface.

Its constant class is passed through the same two-route authorization rule as
the learned predictors. Consequently it rejects both nominal boundaries 3 and
5, for both sham and disturbance states. This is a pre-outcome algebraic
property of the specified control, **not a measured study result**. If a
boundary has both valid and invalid evaluable states, the constant control's
balanced accuracy is algebraically 0.5, with false veto and correct rejection
both 1; if a class is absent, balanced accuracy is undefined by the protocol.
An always-continue schedule control provides the opposite constant decision.
Neither control establishes language utility, sentence understanding, hidden
history inference, or a fitted text model's performance.

This removes the draft's five new text-only fits. The revised plan requires
**five image-only fits**, not ten modality fits, after separate authorization.
Five frozen multimodal checkpoints remain the comparison panel and are not
fine-tuned. No learned comparator is run during intervention commissioning.

## 5. Deterministic controls and evaluator separation

**Schedule-only / always-continue:** authorize the current structurally eligible
registered phase without consulting physical validity. This is not an oracle
physical monitor. For each matched state it also supplies the forced
continuation needed for secondary recovery/physical-outcome observations.
Boundary validity must already have been scored before that continuation.

**Existing camera check at boundary 3:** the candidate is the original
camera-derived drawer-travel check, with saved initial handle reference and
the existing `0.144 m` camera threshold, reapplied at a new boundary. That is
an existing sensing rule with a new invocation time, not a claim that the
original deployment already monitored that boundary. Its scientific validity
requires the main commissioning report to verify preservation of the saved
reference, fresh native camera capture, exception semantics, and no privileged
position/contact input. Ground-truth joint opening and physical dwell remain
separate evaluator measurements and are not fed into this control.

**Boundary 5:** an existing deployable current-retention check is **not
available**. The online `A_to_B_commanded` bookkeeping is not a current physical
grasp detector. Do not transplant a pre-release readiness rule or substitute
privileged evaluator grasp/contact/history as if it were a deployed camera
monitor. Report deterministic-monitor availability by boundary explicitly;
absence at boundary 5 is not a failed prediction or a denominator to pool.

## 6. Verification and limits of this commissioning result

[Synthetic tests](../../tests/test_useful_veto_comparators.py) cover compatible
WAIT removal, genuine phase conflicts, inconsistent original labels, invalid
blocked requests, split leakage, cross-filename pixel conflicts, same-label
pixel leakage across splits, complete CSV command retention, constant-text
matched-state invariance, and the unchanged two-route acceptance rule.
All 10 tests passed with `python3 -m unittest discover -s tests -p
test_useful_veto_comparators.py -v`. They contain no study observations or model
predictions. An attempted second audit to the same output names is rejected
before reading images; reuse a new explicitly chosen output pair for any
subsequent design audit rather than overwriting this milestone.

The dataset audit resolves exact-target consistency, not physical state
observability, useful rejection, online reliability, scene-cue dependence,
distribution coverage, or improvement from language. The commissioning report
and final protocol—not this label audit alone—determine whether the whole
Experiment A design is ready to preregister. No Experiment B or C is run.
