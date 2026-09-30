# Useful-veto execution interruption and author decision

Date: 2026-09-30. **Experiment A is incomplete. No monitoring-efficacy result is claimed.** Experiments B/C remain unauthorized.

## Completed, verified milestones

- `3ec4bc4`: successful synthetic V2 CUDA/determinism preflight and immutable pre-training implementation/configuration. The earlier failed identity-check report remains preserved.
- `970e611`: all five image-only fits completed; all selected checkpoints sealed before held-out evaluation. Each model reproduced 707/707 validation predictions and scored 555/555 on the original success-conditioned test images. This is active-phase classification, not monitor efficacy; see [panel provenance and limitations](useful-veto-image-only-panel.md).
- `a1910bf`: final execution protocol and all source/scene bindings committed and pushed **before** the first study environment. Protocol SHA-256: `71573f574c54c526e21cabd07b7dcb5b522a4edc90f9a4ea9a256903cf86022f`.
- `8a56c04`: partial recovery archive of the first 20 complete sources, their 80 states/continuations and associated native images, plus available blinded working annotations. This was expressly not a final collection seal.

All 169 useful-veto contract tests passed before the final freeze. No prior frozen artifact, model, training recipe, physical kernel, threshold or source seed was changed. The study ran only the approved source block; no source was rerun or replaced.

## FACT: termination and surviving evidence

The collector's execution session returned **exit code 143**. The assistant issued neither a suspension nor a termination signal. PID 479065 was absent when checked at 14:37:29 UTC. The reported exit status is consistent with conventional SIGTERM status, but its sender and cause are unknown. Cgroup `oom` and `oom_kill` counters were both zero; **an out-of-memory kill or execution-time cap is not established**. The raw observation is archived in [termination observation](../../artifacts/research/reviewer_useful_veto_v1/operations/termination_observation_001.json).

The saved collection contains:

| Evidence | Count / scope |
| --- | --- |
| Completed source summaries | 23, seeds 11001–11023 |
| Interrupted source | 11024 |
| Saved matched-state records | 93 / 200 assigned slots |
| Saved schedule-only continuation records | 93 |
| Native RGB captures | 140, including source captures |
| Saved branch for source 11024 | Boundary 3 equal-duration sham, including its continuation |
| Unrecorded slots in source 11024 | 3 |
| Unrecorded slots in unstarted sources 11025–11050 | 104 |
| Learned-model study predictions | 0 |

The missing source-11024 slots are Boundary 3 disturbance and both Boundary 5 assignments. They have **not** been relabeled as physical failures, boundary-unreached states, rejections or observed outcomes. The other 104 slots belong to sources not yet started; these are not completed failed attempts.

No complete `generation_summary.json`, `physical_collection_seal.json`, learned-prediction artifact, final study report or primary uncertainty result exists. No Python exception/failure record was emitted by the collector before termination. A post-interruption integrity audit is distinct from—and must not be backdated or presented as—the pre-inference complete-collection seal.

The [post-interruption integrity audit](../../artifacts/research/reviewer_useful_veto_v1/operations/interruption_integrity_audit_001.json) **passed**. It verified all 93 state digests and paired continuation records, the 140 native PNG file/pixel hashes, source/branch metadata agreement, all 315 files in the earlier checkpoint, and the unchanged 148-source-file / 13-mesh protocol bindings. Its exact inventory distinguishes the three interrupted slots from 104 unstarted slots. No state, annotation judgment or physical outcome was repaired or reinterpreted. The new [read-only auditor](../../scripts/audit_useful_veto_interrupted_collection.py) passed ten temporary-fixture contract tests (4.498 seconds in the root verification run); it imports neither the simulator nor learned models.

All **140** available native images have individually viewed working annotations across nine opaque-ID/boundary batches. Their exact metadata union and four false visibility declarations passed the audit. AI-assisted reviewers did not see assignments, privileged physical truth, downstream outcomes or model predictions. Their per-image records are working annotations, not an independently human-rated dataset or a final all-source seal.

## Resource observation, not cause attribution

Before termination, process/container memory rose as sources accumulated. The last printed container-memory sample was 42,830,249,984 bytes against a 53,687,091,200-byte limit (about 39.9 / 50 GiB). That total includes other processes and file cache. The assistant asked whether the limit could be raised in place and monitored headroom; no resource limit or frozen code was changed.

A source-only audit found a session/controller/bound-authorizer reference cycle. Closing a session closes its renderer but does not explicitly break references to the MuJoCo model, main data or IK scratch data; reclamation depends on Python/native resource lifetimes. Serialization also creates temporary buffers. These facts make delayed reclamation plausible, but do not establish a leak, prove a bounded memory profile or explain exit 143. There was no debugger attachment, injected garbage collection, signal intervention or scientific-code amendment.

## Why the interrupted source cannot silently resume

The preregistered protocol explicitly retained complete compressed source snapshots **in memory only**. Exact restore requires those original bytes, their SHA-256, the MuJoCo version and all controller/evaluator/RNG/model-alias checks. State hashes, native RGB and scalar summaries are not an invertible checkpoint.

The original source-11024 snapshot was lost with the process. Recreating seed 11024 and driving it back to a boundary would be a new execution/replay, not restoration. The completed sham continuation is not a substitute for the unperturbed source or the disturbance branch. The no-rerun rule therefore prevents an implicit retry.

## Proposed author decision — not executed

Approve a **new, versioned operational-resumption amendment**, preserving the existing protocol, files and model panel unchanged:

1. Keep all 93 saved states and their recorded continuations after cross-file/hash verification.
2. Retain the three unfinished source-11024 slots as explicit technical non-evaluable/missing entries, not physical or monitor failures; do not replay source 11024.
3. Execute only never-started seeds 11025–11050, once each, using a separately reviewed bounded-memory worker lifecycle and prospective durable-checkpoint policy. Keep the same scientific predicates, intervention kernels, models, inputs, authorization rule, physical budgets and no-retuning policy.
4. Commit and push the amendment and exact new implementation before any continuation. Preserve the original and resumed provenance separately; do not retroactively claim a single uninterrupted implementation.
5. Reconcile and seal the combined assigned-source population and blind image annotations before any learned inference, then apply the frozen missingness/statistical rules. Even with every remaining source reached, the strict no-replay path permits at most 197 generated states from the 200 assigned slots; all 50 assigned source IDs remain in accounting.

Any replay of source 11024 would require a **different explicit author exception**, with the original branch retained and prospective acceptance rules. No such exception is assumed.

Until that decision, no new study environments, comparator predictions, final results or W1/W8 resolution claims will be produced. The interruption is an operational limitation, not evidence for or against learned monitoring.
