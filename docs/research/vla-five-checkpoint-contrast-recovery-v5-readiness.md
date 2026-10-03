# Experiment B: V4 production preparation and V5 readiness

Preparation baseline: `5409abdfe775d84707371bc7ed78fc71571ed1b4` (`Prepare orphan-aware contrast recovery analysis gate`). Author authority is preserved in [the production-preparation approval](experiment-b-recovery-v4-production-author-approval.txt), including the subsequent explicit instruction to preserve close-before-completion ordering.

## Current preparation status

**READY_FOR_AUTHOR_EXECUTION_REVIEW — NOT EXECUTION AUTHORITY.** Production implementation, 145 guarded pure/mock tests, reserved-seed clearance, all 20 actual non-study workers and final production parent reconciliation passed. The new [V5 amendment](../../eval/research/vla_five_checkpoint_contrast_recovery_amendment_v5.yaml) remains `execution_authorized: false`; its SHA256 is `47905af03631e73527df8670be81684343d5e5c326f83a5c7a6f33aa7bae09a2`. No study execution or scientific analysis is authorized.

The initial unchanged V4 outcome-blind loader reverified 2,331 distinct evidence-file hashes. Its selected identity/completeness output is archived in `artifacts/research/vla_five_checkpoint_contrast_recovery_v4_production_baseline.json` (SHA256 `ea814bc339e7228d93d681f2a6d6c5789aa4fc4293ed3025e6c5148a5217c76f`). This checks preserved evidence, not the scientific values in the 208 completed results.

## Immutable research population

| Population | Assigned | Complete | Permanent orphan | Unstarted |
|---|---:|---:|---:|---:|
| Gated | 450 | 195 | 0 | 255 |
| Ungated | 30 | 13 | 1 | 16 |
| Total | 480 | 208 | 1 | 271 |

Completion is an evidence/lifecycle status, not physical success. The original population is still 480, not 479. The exact ordered queue is the existing `interruption_2_unstarted_queue.json`: original indices 209–479, starting at `seed_12014_model_42_clean` and ending at `seed_12030_model_7777_strong`. No completed cell or permanent orphan is included. No seed, model, condition, ordering, endpoint, timeout, confidence rule, preprocessing, controller, scene, checkpoint, or scientific method is changed.

`seed_12014_ungated` remains `CLAIMED_INCOMPLETE`, with no exit, result or completion marker. Its root cause is `ROOT_CAUSE_UNRESOLVED`. Nothing in this preparation classifies it as SIGSEGV, OOM, CUDA failure, physical failure or gate rejection. No rerun, replacement, fabricated telemetry, imputation or reclassification is permitted. All historical V1/V2/V3/V4 files remain immutable.

## Production implementation

The new operational layer wraps the frozen one-cell worker/evaluator using exception-safe hooks; it does not rewrite the scientific native body. Each assignment receives a fresh process. The production runner is `scripts/run_vla_five_checkpoint_contrast_recovery_v4.py`; real admission is `scripts/vla_contrast_recovery_v4_admission.py`; the future numerical adapter is `scripts/analyze_vla_five_checkpoint_contrast_recovery_v4.py`.

| Source | SHA256 |
|---|---|
| Production runner | `60ada832f032c271e2b498fba2d51c1f5c2ec234a648051010b22bc0eb34424c` |
| Completion adapter | `6103b69cf38c79ba44a23fe141b4e4a9111d67eb6c9127394292f50608f593c1` |
| Analysis adapter | `47aa58f8a03d7a5c4f99d59bd3a59bceeec8725d4503884fa9fa131932569009` |

The author-confirmed lifecycle is:

`READY → durable CLAIM → GO → native/model/environment initialization → exactly one assigned evaluation → environment close → exclusive result write/fsync/hash → completion marker → child ending telemetry → process exit and parent reaping → worker-exit record → parent validation/admission`.

Environment closure remains in the frozen evaluator's `finally` block, before result publication. The parent validates an already reaped worker; it does not infer completion from exit code alone. The full bundle binds exact cell ID, original assignment index, seed, variant, condition, checkpoint, protocol, operational authority, sources, READY/CLAIM/launch, result/hash, completion, prediction journal, exit, telemetry, cleanup and persisted parent validation. Intrinsic validation uses the exact hash-bound AST prefix of the unchanged frozen validator, followed by canonical matched comparisons; numerical estimators are not invoked by admission.

Private workers cannot bypass authority. Lightweight pre-READY checks avoid placing full repository/network checks inside the fixed READY deadline; the child repeats the full authority and frozen-file checks after durable CLAIM/GO and before importing native libraries. Parent scheduling requires an exact original attempted prefix and rejects duplicates, gaps, substitutions, foreign files, fabricated orphan evidence and unvalidated prior attempts.

## Orphan-aware integrity

For all 15 gated assignments at seed 12014, the bound absent shared reference is recorded as `UNAVAILABLE_BOUND_SECONDARY_ORPHAN` with `passed: null`, never `true`. No control is fabricated. All intrinsic checks remain required. Moderate and strong retain their same-model clean initial-state, action, physics and raw-boundary-prefix checks. Exact initialization across all 15 gated assignments, including the five clean checkpoints, remains mandatory, anchored to model 42 clean. Required checks against available controls remain mandatory at every other seed. No exception extends to a different missing reference.

Historical raw false flags remain unchanged; separately bound prior canonical revalidation evidence is not a retroactive edit. Valid completion followed by a native exit can remain COMPLETE only when every required record, including child telemetry and parent integrity validation, actually exists and validates.

## Prospective native-event and stop policy

For any separately authorized future V4 study segment, `new_native_termination_count = 0`. The second new study-worker native termination triggers STOP, including post-completion native exits. This retains the threshold of two. The 206 recorded V2 worker exits were clean; the permanent orphan has no recorded exit and is not counted as a native event. Older pre-V2 events are not new events in this future segment.

A first new native termination allows continuation only under every inherited condition: a healthy parent, valid frozen hashes, a reaped child, no scientific-integrity failure and no positive systemic resource-health evidence. Independent immediate stops remain: integrity or completion/hash failure; non-native worker error; unverifiable cleanup; parent handshake/publication failure; positive container OOM evidence; a reaped PID still visible in GPU process telemetry; parent reconciliation mismatch; unexpected orphan/claim state; or frozen protocol, source, scene or checkpoint mismatch. No automatic restart follows STOP.

Faulthandler, stderr capture, PIDs, exit codes, timestamps, available RSS/GPU telemetry, environment lifecycle and process cleanup checks are retained. Unavailable telemetry is reported as unavailable, not interpreted as a diagnosis or successful GPU-memory reclamation. The preparation does not establish that fresh-process isolation fixes the unknown historical termination.

## Verification and commissioning

The reproducible command is `python3 -B scripts/verify_vla_contrast_recovery_v4_preparation.py`. The saved record is `artifacts/research/vla_five_checkpoint_contrast_recovery_v4_preexecution_verification.json` (SHA256 `1d112038725dab17ef31e1d305671b10daca6d965291f1998d0ee5a213c9e8d1`). All 145 tests passed with zero skipped tests, zero guarded numerical calls and no imported Torch, Torchvision or MuJoCo. Tests cover each required missing-record, identity, checkpoint, hash, ordering, prefix, stale-GPU, parent-proof, journal, false-control-PASS, denominator, Holm-family and historical-mutation failure, as well as synthetic full 20-worker admission and final 271-worker terminal logic. Synthetic fixtures are never research observations or real commissioning evidence.

The actual commissioning used exactly 20 fresh workers: five normal-reference assignments at reserved non-study seed 994001 (ungated; model 42 clean/moderate/strong; model 123 clean), followed by all 15 gated model/condition assignments at reserved non-study seed 994002 with an explicitly synthetic absent-ungated binding. Both identities passed reservation clearance before use: 5,882 working-tree text files, 38 current configuration documents and 4,875 reachable historical text objects yielded no identity/range candidates. The archived seed audit documents exclusions and search limits. Commissioning covered all five checkpoints and all three conditions without executing any study seed. The 20 workers are not 20 independent environment seeds and do not establish scientific performance or long-run stability.

Commissioning exercised the real execution, JSON round trip, journal, close-before-publication, exit, cleanup, matched-prefix and parent-admission paths. All 20 workers exited cleanly, with 20 unique PIDs, zero native terminations and all required parent validations passing. There was no retry or replacement. Actual non-study model inference occurred as authorized. A claim that no model inference of any kind occurred would be incorrect; no study cell or study model inference ran, and no scientific outcome statistics were computed.

Commissioning status: **PASS — operational evidence only.** Prospective source hashes were frozen in the commissioning manifest at baseline HEAD before worker execution; the postcommission preparation commit archives those same bytes and raw diagnostic records. This is not a claim that the new implementation was committed before commissioning.

| Commissioning record | SHA256 |
|---|---|
| `eval/research/vla_five_checkpoint_contrast_recovery_v4_commission.json` | `5f0bac7bd3ec918f660faffe8c8ec685aa9873468487dabd1ba808c554715555` |
| `_v4_commission/summary.json` | `3b5407a07c995a86632a422e9a6ca559690c913fbb7f9944a3aeeafce435c0c9` |
| `_v4_commission/parent_reconciliation.json` | `3ff294e09f46f32cfd4599a3c7d4c2f7243eb2b5ac14c2fc916581904547e366` |
| `_v4_commission_inventory.json` | `24ca33b84cecf1779d42dfef27fc17cf080db0cba9bda05de1e1c5e2941d1183` |

The last three paths use prefix `artifacts/research/vla_five_checkpoint_contrast`. The inventory binds all 204 raw namespace files, including the empty execution lock; it is outside that namespace to avoid a self-hash cycle. V5 also binds the seed audit, explicit non-study mock orphan and captured launcher output. No scientific-success criterion was used to declare this operational PASS.

## Future analysis boundary

The primary gate requires all 450 gated assignments COMPLETE, all required frozen integrity checks valid, and exactly 30 original matched seeds—including 12014—in each of the ten within-checkpoint primary comparisons. No 29-seed gated contrast, eleventh Holm comparison, reduced-denominator estimator or injected ungated row is accepted. The adapter calls the unchanged frozen transition tables, exact McNemar, nominal 95% Tango paired-score intervals and Holm adjustment over exactly ten tests, with per-model-first reporting and the finite five-checkpoint descriptive summary. Numerical dispatch is prepared, not invoked on actual outcomes in this phase.

Ungated accounting stays 30 assigned, at most 29 observed and one permanently missing. No 29-control data are passed through a denominator-30 summary. No new available-case ungated inferential estimator is introduced. Complete matched-control outcome tables are withheld; missing control-dependent checks are disclosed as unavailable. The implementation additionally validates all required available future control bundles, final queue order, final stop/counter state and the all-15 orphan-seed initialization before admitting the full gated population.

The future analysis loader validates real bundles itself; a caller-supplied success boolean or synthetic proof is insufficient. A separately approved, committed/pushed execution-authority sidecar is required for study execution, and scientific analysis additionally requires explicit analysis authorization. No such sidecar is created in this preparation. The numerical adapter exposes no numerical command-line action; its current validation command is identity/completeness/hash-only.

## Remaining risks and final handoff gate

The native root cause remains unknown. A finite 20-worker diagnostic cannot exclude rare crashes, future resource exhaustion, an infrastructure interruption, or later integrity failures. GPU process/memory visibility may be restricted. Seed reservation checks concern available working-tree text, configuration ranges and reachable repository history, not binary payload contents or unreachable/external histories. The mock missing reference tests admission behavior, not recovery of the real orphan. Prospective stop events can still leave missing assignments without permission to rerun them.

V5 is frozen as `READY_FOR_AUTHOR_EXECUTION_REVIEW` with `execution_authorized: false`, after commissioning passed. It binds original protocol, V1–V4, immutable 208 evidence, permanent orphan, exact 271 queue, production sources, tests, commissioning records and raw inventory, zero native-counter baseline, threshold two, systemic stops and the primary eligibility rule. The future output namespace is `artifacts/research/vla_five_checkpoint_contrast_recovery_v4`; commissioning used the distinct `_v4_commission` namespace. No study cell, current-result success/rejection/effect statistic, paired test, interval, Holm computation, offline join or replication conclusion ran in this phase.

Both read-only validation entrypoints passed after commissioning:

- `python3 -B scripts/run_vla_five_checkpoint_contrast_recovery_v4.py --validate-only --amendment eval/research/vla_five_checkpoint_contrast_recovery_amendment_v5.yaml`
- `python3 -B scripts/analyze_vla_five_checkpoint_contrast_recovery_v4.py --validate-current --settings eval/research/vla_five_checkpoint_contrast_recovery_amendment_v5.yaml`

The latter reverified raw commissioning inventory and historical evidence without decoding scientific study-result values. Accounting remains 208 COMPLETE (195 gated, 13 ungated), one permanent orphan and 271 UNSTARTED (255 gated, 16 ungated). Primary analysis remains ineligible. The final verification record is `artifacts/research/vla_five_checkpoint_contrast_recovery_v4_final_verification.json`. After exact-file commit and private-remote verification, STOP for separate author execution approval; do not launch the remaining queue.
