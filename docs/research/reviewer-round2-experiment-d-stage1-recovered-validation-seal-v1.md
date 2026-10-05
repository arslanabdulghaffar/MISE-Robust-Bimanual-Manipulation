# Experiment D Stage 1 — recovered validation completion and train/validation seal

Status: **COMPLETE — STOP FOR AUTHOR REVIEW BEFORE TRAINING**.

This report covers only the accepted accounting recovery, one collection attempt each for validation sources 14129 and 14130, train/validation sealing, and the recovery-aware remote provenance barrier. Counts below are accounting/support checks, not scientific outcome results.

## Repository and authorization

- Accepted recovery baseline: `ec9478ada15f004e5e317e49a37ccd59b3b60c02`.
- Committed/tested continuation used for both collections and sealing: `e3c084b70d415564504bfb6f5cc02033a6a7d4b4`.
- Seal-freeze commit, pushed and verified against live private `research/main`: `7f4bd6a39867642389c92a22788e869940cf694c`.
- Recovery-aware REMOTE event: `artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger/000393.json`; SHA256 `f4fb8565385c4a8748db9f6736e77452d65ad59c806f5f9a46863998de28ea99`.
- This report and the REMOTE event are archived in a later metadata-only commit. That final archival commit is distinct from the historical seal-freeze commit recorded above; it does not alter the seal.
- The original authority, review protocol, scientific source freeze, original coordinator and accepted recovery inputs remain unchanged. The versioned coordinator routes the authorized state/accounting interfaces through the recovery-aware implementation, with the original scientific logic and strict future lifecycle verification preserved.
- Pure regression: **744 tests across 28 suites passed before collection**. No native environment, model or scientific checkpoint was constructed/loaded by those tests. Live preflight passed before source 14129.

The continuation remains limited to the two validation sources and seal/provenance operations. Training, model inference, scientific effect analysis, final-test collection, D2 episodes, D3 projections, manuscript revisions, model namespaces, scientific network initialization and ImageNet weight loading are all unauthorized in this continuation. No retry, replacement or further accounting recovery is authorized.

## Source 14128 remains explicitly recovered

- Scientific evidence: `GENERATED_EXISTING_VERIFIED_COLLECTION`.
- Assignment accounting: `SATISFIED_BY_AUTHORIZED_ACCOUNTING_RECOVERY`.
- Lifecycle: `RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN`.
- Original outer exit and reap: **UNKNOWN**. No ordinary TERMINAL or parent-exit record was fabricated.
- Amendment SHA256 unchanged: `343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c`.
- Adoption SHA256 unchanged: `950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe`.
- All **20 original source files (446,570,315 bytes)** rehashed after sealing and matched the recovery inventory. No source byte was changed, regenerated or replaced.
- Original ledger events **1–383** and all **894** pre-recovery ledger/assignment files remain byte-identical.
- Every new normal event **384–393**, including REMOTE, contains the exact approved `accounting_recovery_sha256`.

## New validation sources

| Check | Source 14129 | Source 14130 |
|---|---|---|
| Attempted | Yes, once | Yes, once, after 14129's verified ordinary terminal |
| Normal durable outer terminal | Yes | Yes |
| Environment closed before completion | Yes | Yes |
| Inner worker reaped / actual exit code | Yes / 0 | Yes / 0 |
| Outer process reaped / actual exit code | Yes / 0 | Yes / 0 |
| B3 sham / disturbance | GENERATED / GENERATED | GENERATED / GENERATED |
| B5 sham / disturbance | GENERATED / GENERATED | GENERATED / GENERATED |
| Model inference calls | 0 | 0 |
| Retry / replacement | None / none | None / none |

The frozen B3 intervention remained -1.0 N for 30 control ticks followed by 15 zero-force settling ticks; its sham retained the matched 45 ticks. B5 set action index 11 to the **absolute +0.22-rad target for all 15 ticks**, not the previous value plus 0.22. Its sham retained the original saved actuator vector for the same 15 ticks. Collection mechanics, labels, seeds and timings were not changed.

The outer terminal descriptors and inner completion/reap evidence are bound in `artifacts/research/reviewer_round2_experiment_d_stage1_recovered_validation_seal_verification_v1.json`. Both inner and outer process IDs were also observed absent after completion; that current observation supplements, rather than substitutes for, their durable reap records.

## Final source accounting and support

Exactly TRAIN 14001–14100 and VALIDATION 14101–14130 exist: 130 source clusters with no extra, missing, capacity, replacement or final-test source.

- TRAIN: **100 ordinary terminal assignments**.
- VALIDATION: **29 ordinary terminal assignments + 1 authorized recovered accounting assignment (14128)**.
- VALIDATION unknown-outer-lifecycle count: **1**.
- Unattempted validation assignments: **0**.
- Active assignment: **None**; no task-owned workers remain.

| Split | Eligible phase 3 | Eligible phase 5 | VALID | INVALID | INDETERMINATE | GENERATED | BOUNDARY_UNREACHED | TECHNICAL_MISSING |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TRAIN | 200 | 200 | 194 | 206 | 0 | 400 | 0 | 0 |
| VALIDATION | 60 | 60 | 57 | 63 | 0 | 120 | 0 | 0 |

Class/target support gate: **PASS**. Both targets and known VALID/INVALID examples are present in both splits. The frozen common mask contains **520 eligible records and zero exclusions**, identically shared by P0, P1, V0 and V1. No rebalancing, relabeling, extra seed or test-data access occurred.

These counts establish the seal's eligibility only. No monitoring accuracy, BMA, model comparison, scientific effect estimate or hypothesis test was computed.

## Leakage and identity checks

| Check | Status |
|---|---|
| TRAIN-to-TRAIN cross-source collisions | PASS — none |
| VALIDATION-to-VALIDATION cross-source collisions | PASS — none |
| TRAIN-to-VALIDATION collisions | PASS — none |
| Common record mask across all four D1 cells | PASS — identical |

The frozen checks bind environment seed, source trajectory, snapshots and branch descendants to the source cluster. The image audit includes native PNG, decoded RGB and frozen resized RGB identities for **780 source/branch PNGs**. Within-cluster reuse is not treated as an independent source or a cross-source collision. No snapshot was deserialized or replayed during sealing.

## Canonical sealed package

All three documents contain identical recovery disclosure, including 29 normal validation terminals, one recovered accounting assignment, one unknown outer lifecycle, the exact amendment/adoption bindings, and no rerun/replacement.

| Artifact | Canonical repository path | Bytes |
|---|---|---:|
| Manifest | `data/reviewer_round2_experiment_d_v1/manifests/train_validation/records.json` | 2,042,462 |
| Seal audit | `data/reviewer_round2_experiment_d_v1/manifests/train_validation/seal_audit.json` | 976,199 |
| Stage 1 validation | `data/reviewer_round2_experiment_d_v1/manifests/train_validation/stage1_audit.json` | 745,813 |

SHA256:

- Manifest: `81da0d4808c58ab0774a4f3939da289c1ef7e7fc302839dd1ff9709ab4b591f2`.
- Seal audit: `ee317ab8f47461627666ec6cf9f7ce37c565e6bcaf7f28492dcb70cd981dd1f2`.
- Stage 1 validation: `28237594a86c1583d45c1797613e80c3de837a8013e7c1ad3c906d8a527f8277`.

Each seal was checked against its exact committed Git bytes and SHA256 at live `research/main` = local HEAD = `7f4bd6a39867642389c92a22788e869940cf694c` before the recovery-aware REMOTE event was appended. The barrier succeeded, with no obsolete pre-recovery event reused.

## Archival scope and retention

The seal-freeze commit added **1,564 exact intended small-provenance files (6,078,044 bytes)**. These include the source claim/start/completion/reap/record metadata, historical and new ledger events, ordinary outer terminal metadata, outer logs, seal outputs and verification/retention metadata; eight other selected provenance files were already tracked and unchanged. No broad directory staging was used.

The retained source population comprises **2,600 local files / 58,054,083,020 bytes**, including **57,740,793,024 snapshot bytes**. The seal manifest binds 2,210 files; the supplemental retention inventory binds the other 390 lifecycle/log files. Large snapshots/images and other local scientific payloads were not copied into Git, deleted, cleaned up or regenerated. Their canonical retrieval root remains `data/reviewer_round2_experiment_d_v1/sources`.

**OFFHOST_BACKUP_NOT_VERIFIED**: Git provenance is not a backup of the large scientific payloads. Replaying artifact verification after a fresh clone still requires access to those retained, hash-matching local payloads.

Audit records:

- `artifacts/research/reviewer_round2_experiment_d_stage1_recovered_continuation_tests_v1.json`
- `artifacts/research/reviewer_round2_experiment_d_stage1_recovered_live_preflight_v1.json`
- `artifacts/research/reviewer_round2_experiment_d_stage1_recovered_validation_seal_verification_v1.json`
- `artifacts/research/reviewer_round2_experiment_d_stage1_recovered_retention_inventory_v1.json`
- `artifacts/research/reviewer_round2_experiment_d_stage1_recovered_seal_remote_verification_v1.json`

Independent read-only review reproduced the support/mask counts, recovery disclosure, stored image identity checks, ordinary new-source lifecycle checks, and original-source/ledger hash preservation without scientific execution. No blocking issue was found.

## Explicit zero-work boundary

| Out-of-scope activity | Count |
|---|---:|
| Scientific fits started | 0 |
| Scientific checkpoints created | 0 |
| Final-test sources attempted | 0 |
| Scientific inference calls | 0 |
| D2 scientific episodes | 0 |
| Scientific effect analyses | 0 |
| D3 projections | 0 |
| Manuscript changes | 0 |

No scientific network was initialized, no ImageNet weights were loaded and no model output namespace exists. The only new scientific execution in this continuation was the two specifically authorized source collections. Sealing/provenance checks were metadata and identity verification, not outcome analysis.

**STOP FOR AUTHOR REVIEW BEFORE TRAINING.** The successful remote seal is not permission to start P0, P1, V0, V1 or D2 augmented training.
