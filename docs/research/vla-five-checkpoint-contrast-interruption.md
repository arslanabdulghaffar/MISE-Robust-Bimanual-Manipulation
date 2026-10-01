# Experiment B — native interruption, not a scientific result

Status: **HALTED; author direction required before further execution.**

The execution freeze `600edc2e70bbaaf61289c8f28df04a848d02255c` was committed
and pushed to private `research/main` before collection. It includes the final
protocol, all checkpoint/source bindings, seed audit, completed reviewer A3
supplement, and 121 passing pure commissioning tests. The final protocol SHA-256
is `f4e3d996d1e1ff29682885ec3d74204e630650b3e9a02ca6c0fdc6ad44958af2`.

## Observed execution and preserved evidence

Only the first assigned episode completed: **seed 12001, shared ungated
control**, successful by the independent physical evaluator. It completed
symbolic steps `[1, 7, 2, 3, 4, 5, 6]`, executed 4,122 control steps, and recorded
zero learned decisions, direct-object-write violations or Python runner
exceptions. Its measured episode wall time was **12.0511 seconds**.

The claim, full result, checksum-bound completion marker and completed-cell log
were published. The completion marker records that the evaluation function had
returned through environment closure. The result SHA-256 is
`7ac537f3ab55a197515ccf18bd39abb9a0ad2ad0055df253755fd6b7b7844d8d`.
This valid completion is retained, not discarded or scheduled for repetition.

The worker then exited with return code **−11 (SIGSEGV)** at
`2026-10-01T01:05:02.409540+00:00`. Its total measured subprocess duration was
**18.0763 seconds**, including initialization and the completed control. The
launch record was created at `01:04:44.273034+00:00`; this is not the runtime of
the intended complete experiment. The parent stopped and did not launch another
worker. No second episode claim exists.

The crash is localized only to the interval after durable control completion
and its log line, and before the next cell's claim. That interval includes
ordinary bookkeeping and initial construction/loading of the next checkpoint.
No native stack trace was saved. **The exact cause is not established**; this
record does not diagnose a model, CUDA, renderer, memory-capacity or checkpoint
failure. No reproduction, model invocation, simulator sanity or automatic
resume was attempted to investigate it.

The actual worker recorded OSMesa, Python 3.12.3, MuJoCo 3.13.0, Torch 2.14.0,
Torchvision 0.29.0, NumPy 2.4.4, Pillow 12.2.0, CUDA 13.0 and an H100 NVL MIG
3g.47gb device, matching the inherited runtime metadata. Matching versions,
hashes and pure tests do not establish native-runtime correctness.

## Assigned population remains intact

| Assignment | Assigned episodes | Completed observations | Unstarted |
| --- | ---: | ---: | ---: |
| Shared ungated | 30 | 1 | 29 |
| Five checkpoints × clean/moderate/strong | 450 | 0 | 450 |
| Total | **480** | **1** | **479** |

There are zero claimed-but-incomplete physical episodes and zero recorded VLA
predictions. For each checkpoint (42, 123, 2026, 3407, 7777), each condition has
**0 observed of 30 assigned**, not a 0/30 success rate. All 479 remaining cells
are unstarted/unobserved, not physical failures, rejected authorizations,
replacement candidates or excluded environments.

The machine-readable [interruption audit](../../artifacts/research/vla_five_checkpoint_contrast_interruption.json)
retains all 480 cell identities/statuses, null unavailable per-model scientific
endpoints, the worker exit, and exact hashes of the original operational files.
All 46 protocol-bound source files, five checkpoints, scene and 13 meshes were
rechecked unchanged. All files tracked at scientific base `f5f2447` remain
unchanged. An independent read-only audit confirmed the same accounting and
that the worker process had exited.

The completed-study aggregate, registered analysis and publication-data
outputs have **not** been created. Creating them now would incorrectly seal an
incomplete factorial population. No per-model contrast effect, exact paired
test, Holm adjustment, boundary-failure distribution or offline/closed-loop
association has been estimated for Experiment B. No selected visualization
stream was reached because the one completed cell was ungated.

## Part A is complete and independent of this interruption

The [reviewer A3 uncertainty supplement](reviewer-a3-uncertainty-analysis.md)
and its [immutable artifact](../../artifacts/research/reviewer_a3_uncertainty.json)
are already committed and pushed. The clean finite-panel accuracy is 97.3333%,
with trajectory-cluster percentile95 interval [97.2209%, 97.4450%], based on
10,000 whole-trajectory draws with PCG64 seed 271828. The five fitted models are
fixed; 24 represented trajectories, not their 10,080 dependent records, are
resampling units. All 24 trajectories are imperfect for every model.

The supplement reports six offline conditions and 17 retrospective matched
binary effect intervals. Identical clean closed-loop vectors give a 0 pp
effect with nominal paired-score95 interval [−7.1348, +7.1348] pp, not
equivalence. Adaptive versus cautious-only is +3 pp [−0.8103, +8.4519]; gated
dwell full-task versus baseline is +5 pp [−0.2472, +11.6487]. Those additions
do not change original inference, study limitations or multiplicity families.

Experiment A remains exactly frozen: 200 assigned slots, 197 observed states,
three technical-missing slots, primary estimate withheld, bootstrap not run.
Its negative learned-monitoring result has not been reinterpreted or repaired.

## Inference and required author decision

Reviewer W9 is **not yet materially addressed by new closed-loop evidence**.
There are no new gated observations from which to infer replication, checkpoint
heterogeneity or the proposed asymmetry between physical invalidity and visual
corruption. The one completed control provides no such inference.

The authorized 480-cell experiment is unfinished, rather than scientifically
negative. Its frozen interruption contract requires stopping without automatic
repair/retry. Completing this same scientific design requires author approval
for narrowly scoped native-runtime diagnosis and, if needed, a separately
committed/pushed operational recovery amendment. Any such amendment must retain
the successful control and all original logs, leave the 479 unstarted cells
unimputed, and preserve all scientific factors and checkpoints. Any extra
simulator diagnostic needs explicit authorization and a separately audited
non-study seed; none is presumed here.

No additional scientific experiment is proposed at this point: first resolve
the operational blocker to the already authorized study. Experiment C and
manuscript revision remain deferred. **STOP for author review.**
