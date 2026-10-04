# Experiment D — authorized commissioning recovery V2

## Authority and immutable starting point

Recovery begins at `eb409ac1fd7b27116512f2ca32d2883b9d1cde5c`, verified against private `research/main`. The complete author approval is preserved in `reviewer-round2-experiment-d-recovery-authority-v2.txt`. This phase permits the minimal output-path repair, pure regression tests, one newly frozen synthetic model attempt, six conditional non-study D2 workers and a review-only final protocol if all gates pass. It does not authorize scientific D collection, training, inference, evaluation or analysis, manuscript changes, Experiment C or a second task.

The failed V1 attempt remains historical evidence. Its status stays `FAILED_BEFORE_FIT_OR_INFERENCE`; its initialization remains `NOT_DURABLY_ATTESTED`. No later result upgrades that attempt. Its failure report, original authorities, first generated PNG, old test reports, blocked source freeze and blocked verification report are unchanged. Pre-repair preservation verification checked all 250 inventory payloads, including the 20 local snapshots, totaling 4,499,593,935 bytes.

The accepted collection record is reused unchanged: 12/12 workers, 825.920689 s, 40 generated branch records, eight deliberate unreached slots, 40 restore/RGB/intervention checks, four twin-continuation comparisons and 56 closed sessions. Seeds 1000001–1000012 are not rerun or replaced.

## Minimal repair and path boundary

Only `scripts/commission_reviewer_round2_d_models.py` changes in the existing commissioning execution path: resolve the CLI output through the existing repository-root path helper, pass the canonical path into the existing authority, require equality with `permit.output`, and use that permitted absolute output before fixture/provenance construction. The initial repair diff is six insertions and one deletion. No production model, training recipe, augmentation, RNG, inference, authorizer, simulator, evaluator, A/B source or scientific assignment is changed.

Relative output resolves against the repository root rather than an incidental process working directory. Authorized absolute output is unchanged. Existing traversal, scientific-namespace and symlink-escape guards remain in force, and existing output still cannot be overwritten. Thirteen new regression tests exercise the actual fixture exporter with model operations mocked, including the exact earlier failing invocation in an isolated temporary repository and byte equality of committed V1 evidence.

The fresh output is `artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2/training_smoke`. It is deliberately a new subdirectory inside the existing commissioning-only boundary; the suggested top-level V2 root would require broadening the unchanged authority. V2 authority additionally binds this exact absolute destination. Nothing in the old `training_smoke` is edited, renamed or overwritten.

The only other modified existing file is the pure-test supervisor, to register additional tests as requested. All observation, parent-process, audit and final-protocol support is added in new files. No unrelated cleanup or refactoring is included.

## Synthetic model commissioning and independent observation

The new observer calls the repaired original orchestrator with the same arguments. It forwards original function arguments and return objects, without changing labels, model tensors, training order, RNG seeds, optimizer behavior, augmentation draws or inference decisions. Initialization hashes are durably recorded for fitting seeds 42, 123, 2026, 3407 and 7777 before any fit. Repeated seed-42 initialization during fitting must match its first attestation.

The five tiny fits remain P0/P1/V0/V1/D2 augmented, each at fitting seed 42 and 12 epochs, using only generated random RGB fixtures. They are not any of the 25 future scientific fits. The observer checks actual training/validation item counts and matched D1 batch ordering. Every saved checkpoint is reloaded for eight synthetic boundary fixtures across five contrast factors, yielding 200 planned inference calls in total. Losses, selected epochs and predictions are retained solely as operational provenance and are not interpreted as scientific performance.

Live augmentation observations must cover 48 P1/V1 paired image–epoch groups and 72 D2 groups with three command variants each, for 312 augmentation calls. Read-only snapshots around actual calls compare Python, NumPy, Torch CPU/CUDA, active isolated dropout and DataLoader-generator state. Native RGB dimensions, operator factors/order, identity branch, bilinear 128×128 resize and returned ImageNet normalization are checked on the original preprocessing return values. Expected preprocessing coverage is 1,016 calls: 816 training/clean-validation and 200 inference calls. This verifies execution of the frozen policy, not a statistical estimate of its sampling distribution.

Policy remains probability 0.8; brightness U[0.8,1.2], contrast U[0.7,1.3], saturation U[0.8,1.2]; all three PIL ImageEnhance operators in shuffled order before resize/normalization. Its unchanged RNG key is `mise-D-photo-v1|fit_seed|epoch|sealed_decoded_image_sha256`, using the first eight big-endian SHA-256 bytes. No exact strong-test factor 0.25 is introduced into training.

A fresh parent records launch, stdout/stderr, actual exit and reaping. Its 3,600-s operational cap covers only this synthetic model process; it does not change a controller or scientific timeout. Any failure preserves the attempt and prevents D2 commissioning. V2 commissioning is not PASS until both the model/witness checks and normal parent exit reconcile.

## Conditional D2 commissioning

Only after the complete model gate passes may a new `reviewer_round2_d2_commissioning_v2.yaml` authority be frozen. Exactly six fresh workers use the already reserved 1000013–1000018 identities: original seed-42 checkpoint at contrast 1.0/0.5/0.25, then the synthetic augmented checkpoint at the same factors. Their canonical `.../reviewer_round2_d_commissioning_v1/d2` paths were unused at the recovery baseline; they are new records, not replacements for V1 artifacts.

Gate transforms operate on copies; controller RGB remains native. The frozen DAG, authorization, recovery, evaluator, control budget and task-success definition remain unchanged. Worker closure precedes durable completion; the parent reaps and validates bound result/completion bytes. Process lifecycles are checked without terminating unrelated GPU jobs. The 900-s D2 operational worker cap is unchanged. No augmentation effect or task-success comparison is computed from this operational population.

## Audit, preservation and readiness

The refreshed audit covers all reachable historical text/configuration blobs and every historical path identity at the new approved baseline. Exact approved reservation/specification blobs are distinguished from actual use, never exempted by a general D prefix. Scientific assignments remain D1 14001–14180 (100/30/50), unused capacity 14181–14200; D2 15001–15030, unused capacity 15031–15050. Capacity is not replacement or outcome-dependent expansion. The old failed synthetic fixture is explicitly preserved. Later checks may recognize only exact, fully validated, newly authorized non-study D2 use.

Two independent human annotators and blinded adjudication remain unconfirmed: `OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED`. Operational commissioning readiness is separate from observability-primary scientific readiness. No AI-only substitute is used. Even a final `READY_FOR_AUTHOR_EXECUTION_REVIEW` protocol retains all five scientific authorization flags as false.

## Final recorded outcome

**Operational commissioning PASS; final provenance preparation BLOCKED.** No final READY V1 protocol was created. This is not scientific execution approval.

- Pure/synthetic tests: 223/223 passed across 13 suites, including all 169 prior tests and 54 new regression/witness/audit tests. No assertion was weakened.
- Collection: the accepted 12/12 workers were reused, not rerun. All 250 V1 inventory payloads remain byte/hash unchanged; the failed V1 attempt remains `FAILED_BEFORE_FIT_OR_INFERENCE` with initialization `NOT_DURABLY_ATTESTED`.
- Model V2: five seed-42 synthetic fits, each traversing all 12 epochs; 200 boundary-inference calls; normal exit 0 and parent reap. Parent wall time was 133.467853 s. Actual initialization hashes were durably published for all five fitting seeds before any fit.
- Live checks: 48 matched P1/V1 image–epoch groups; 72 D2 image–epoch groups with three command variants; 312 augmentation calls, including 62 identity-branch calls; 1,328 unchanged RNG-state checks, 1,128 DataLoader-generator checks and 480 isolated-dropout checks. All 1,016 native-photometry/resize/normalization checks passed. These are operational checks, not estimates of model quality or augmentation effectiveness.
- D2: exactly six reserved fresh workers (1000013–1000018) passed, with total supervisor wall time 61.726218 s. All checkpoint/protocol bindings, gate-copy isolation and unchanged controller-RGB checks passed. Every environment closed before completion publication; every worker exited normally and was reaped. No success rate or augmentation effect was computed.
- Cleanup: all seven recorded model/D2 PIDs were absent from `/proc` after exit. GPU-wide process visibility returned `[Insufficient Permissions]`; the conclusion is limited to no stale **task-owned** worker observed, not global GPU idleness. See `recovery_v2/operational_integrity_v2.json`.
- Seed refresh: the full audit was rerun after D2, covering 102 reachable commits and 8,153 unique historical text/configuration blobs (555,249,492 bytes), with no collisions or parse errors. The separate current-state check verified only the exact six newly approved non-study D2 uses. Both the baseline audit and post-D2 refresh output are retained; scientific assignments and unused capacities did not change.
- Provenance inventory: 447 payloads totaling 6,250,563,227 bytes, excluding the new inventory's own bytes. Fifty-eight checkpoint/snapshot binaries totaling 6,180,012,012 bytes remain local with committed hash/size bindings. Small evidence is committed. Off-host binary backup remains `NOT_VERIFIED`; no retrieval guarantee is asserted.

### Separate frozen static-checker blocker

The metadata-only proof command failed before producing `trajectory_equivalence_v2.json`:

`ValueError: PROVENANCE_PREPARATION_FAILED: Frozen authorizer has an unaudited call; no-later-model claim cannot be issued`

At `scripts/useful_veto_harness.py:151`, the frozen authorizer contains `digest(self.env.render("top").tobytes())`. The AST walker in `scripts/prepare_reviewer_round2_d_provenance.py:96` sees both `self.env.render` and `self.env.render('top').tobytes`; its frozen allowlist includes only the first. The latter is the exact, sole unmatched call. Both files are byte-identical to `eb409ac`; the checker therefore cannot pass the actual frozen source. The prior simplified synthetic fixture omitted the nested call and did not expose this coverage gap. This is a metadata-checker defect, not a failed model/D2 commissioning result or evidence of a scientific trajectory mismatch.

No helper, frozen authorizer or assertion was changed to bypass the gate. No proof was fabricated, no READY protocol was emitted and no model/native work followed the blocker. The exact failure, call sets and source hashes are archived in `recovery_v2/provenance_preparation_failure_v2.json`. The new `reviewer_round2_d_source_freeze_v2.json` binds the observed 208-source/13-asset candidate package; it is not an execution authorization or a completed trajectory proof.

The new `artifacts/research/reviewer_round2_experiment_d_preexecution_verification_v2.json` records `BLOCKED_FINAL_PROVENANCE_STATIC_AUDIT` while separately verifying successful model, D2, reused collection, tests, preservation, inventory and seed evidence. Full READY-document verification was not run because no READY document exists. The historical draft remains `DRAFT_NOT_EXECUTION_READY`.

Requested next author decision: narrowly approve a **new versioned metadata-only checker**, preserving the old one, which validates the exact audited render-to-byte-serialization chain. Add pure AST regression coverage using the real immutable authorizer, plus negative learned-call/malformed-chain cases. Then regenerate and verify only the new metadata package. No collection, model training, inference or D2 episode needs rerunning.

Human staffing remains `OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED`. `execution_authorized`, `training_authorized`, `study_collection_authorized`, `model_inference_authorized` and `scientific_analysis_authorized` all remain false. No scientific D collection, training, inference, closed-loop execution or outcome analysis ran; no manuscript, historical A/B evidence, Experiment C or second-task work was changed or executed.
