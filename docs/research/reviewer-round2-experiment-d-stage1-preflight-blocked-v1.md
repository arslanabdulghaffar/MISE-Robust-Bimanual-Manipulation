# Experiment D Stage 1 — blocked before scientific execution

Status: **BLOCKED_STAGE_SPECIFIC_AUTHORIZATION_INTERFACE**. The author approved Stage 1, but the frozen entrypoints cannot express the complete approved permission boundary without an additional reviewed interface. No scientific assignment was claimed or attempted. This is a preflight finding, not a failed experiment and not a revocation of the author's Stage 1 approval.

## Verified starting state

Local HEAD and live private `research/main` both matched `67c80f983b581a13d48a026373d835d9193579b9`. The existing containing-commit verifier passed all 233 committed bindings. The review protocol SHA256 is `71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2`; all 217 frozen source and 13 asset hashes match. All six registered package versions match. No existing tracked file changed. The six unrelated untracked files were not opened, hashed, or staged.

The approval is archived in [reviewer-round2-experiment-d-stage1-author-approval-v1.txt](reviewer-round2-experiment-d-stage1-author-approval-v1.txt), with only CRLF-to-LF normalization and a terminal newline added. The machine-readable [preflight record](../../artifacts/research/reviewer_round2_experiment_d_stage1_preflight_blocked_v1.json) binds both the original attachment hash and archived text hash, the protocol, source freeze, prior verification, prior seed audit, and exact 20-file addition delta from `4ba2a2a` to `67c80f9`.

## Blocking interface findings

1. **Stage-specific denials are not consumed by the frozen authority.** `src/mise/reviewer_round2_d_authority.py:19` maps `closed_loop` to `execution_authorized`; lines 160–162 also require that generic flag for scientific collection/training. Merely copying the full review protocol, setting the old execution flag true, and adding `d2_scientific_closed_loop_authorized: false` would not enforce that denial. Excluding the results namespace can block the current D2 runner, but is not an implementation of the requested explicit Stage 1 operation contract. Do not modify the historical protocol or silently enable a broader generic authority.

2. **The authorized annotation export requires forbidden analysis authority.** `scripts/annotate_reviewer_round2_d.py:27` and `:37` call `authorize("analysis", ...)` for the public export and private map. Stage 1 explicitly requires `scientific_analysis_authorized: false`. The frozen CLI therefore cannot perform the approved export under the required false analysis flag. No flag was flipped and no guard bypassed.

Independent read-only reviews found no discrepancy in the frozen B3/B5 mechanics, matched initialization, augmentation, D1/D2 training recipes, selection criteria, fixed populations, or once-only final-test continuation logic. The blockers concern stage authorization and execution coordination, not a request to change those scientific procedures.

## Required scope of an author-reviewed operational repair

Recommend a new versioned, narrowly scoped Stage 1 authority/entrypoint adapter and pure regression tests, preserving all frozen scientific implementations, artifacts, and the review protocol. It must explicitly deny final-test model inference, contrast inference, D2 closed-loop execution, scientific effect analysis and D3 projection while permitting only the approved collection, training, registry, sealing and blind-export stages. Export must reuse the frozen blinding, PNG checks and rubric without granting analysis authorization. Do not monkeypatch or call around existing guards.

The coordinator and metadata checks must also enforce:

- Terminal TRAIN accounting before VALIDATION; complete source accounting and class/target support before seal publication; within-split as well as cross-split cross-source native-image/snapshot identity checks. The existing class-support validator is available, while the existing sealer checks cross-split identity reuse only.
- Train/validation seal committed, pushed and remotely verified before the first fit. Preserve the fixed training order and durable outer claim/start/failure/reaped-exit records, including failures before the trainer's own plan publication. No retry, replacement or adaptive order.
- One immutable authority identity across collection, corpus seals and training. Their existing integrity checks compare its exact SHA256; do not rewrite that authority between stages.
- Registry provenance for all 25 fits, including architecture, augmentation, complete epoch history, corpus seals and five original D2 reference checkpoints. The existing registry binds some fields transitively through training provenance, but does not emit all requested fields or the original references directly.
- Remote model-registry freeze before any final-test source. The existing final-test barrier already checks the committed registry and matching live remote HEAD; retain it.
- Separate outcome/annotation integrity metadata: the observation sealer correctly excludes continuation outcomes. Prepare independent randomized annotator manifests and keep private mapping/outcomes unavailable to raters. Do not assign fictitious humans.

No adapter, source repair, active execution authority or new scientific protocol was created in this blocked preflight. Those exact implementation hashes cannot be bound honestly before the required interface is reviewed and implemented.

## Resources and retention

Starting repository filesystem availability was **309,497,390,170,112 bytes**; ending observation was **309,500,544,286,720 bytes**. This is reported shared-filesystem availability, not a per-user quota guarantee; the increase is not evidence of task cleanup. `/tmp` reported 974,788,890,624 bytes available. Scientific payload created: **0 bytes**.

The CUDA runtime reports **NVIDIA H100 NVL MIG 3g.47gb**, 49,480,335,360 free GPU bytes of 49,794,777,088 total. The initial `nvidia-smi` memory query lacked permission; the CUDA property/memory query succeeded without constructing a model, loading a checkpoint or performing inference. Host available RAM was 2,091,112,304,640 bytes, but the relevant container memory limit is **53,687,091,200 bytes**, with 13,785,198,592 bytes used at observation. CPU quota is eight cores. No stale task-owned worker was observed.

Prospective local retention planning reserves 110 GB scientific high estimate, another 110 GB recovery allowance and 25 GB headroom. Reported storage exceeds that 245 GB planning threshold. If execution is later cleared, retain all claims, failed attempts, snapshots, native images, selected/intermediate checkpoints and small metadata append-only; commit payload SHA256/size manifests and recheck storage/container headroom before each worker/fit. No cleanup, overwriting, retry or replacement is authorized by this plan.

Backup status remains **OFFHOST_BACKUP_NOT_VERIFIED**; no independently verified backup destination is available. Shared NFS is not represented as a separately verified backup. Namespace writability was checked via existing-parent access only; no scientific directory was created. Full execution preflight must be repeated after the interface repair and before collection.

## Seeds, accounting and remaining work

The prior V3 seed audit remains historical PASS through `4ba2a2a` (103 commits); it was not relabeled as a new current-HEAD full-history scan. The exact 20-addition delta to `67c80f9` was bound and reviewed, with no collision indication. Known D1 split/capacity fields were explicitly checked because the generic historical extractor does not fully cover those arrays. All three scientific namespaces are absent, including dangling symlinks.

Assignments remain TRAIN 100 (`14001–14100`), VALIDATION 30 (`14101–14130`), FINAL TEST 50 (`14131–14180`) and D2 30 (`15001–15030`). Unused capacities remain unassigned and are not replacement pools. **Zero sources have been attempted or terminally accounted; unattempted sources are not technical-missing records.** No B3/B5 state, label count, continuation outcome or class-support result exists for this stage.

All 20 D1 and five D2 augmented fits are **NOT_STARTED**. There are no selected epochs, new checkpoint hashes, scientific registry, corpus seals or blinded annotation package. These are pending deliverables, not completed or failed results. The prior 300-test PASS remains historical evidence; those tests and commissioning were not rerun here.

Human staffing remains **OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED**. All five historical review-protocol flags remain false. No scientific collection, training, final-test model inference, D1 primary analysis, D2 episodes, D3 model projections, MuJoCo construction, human/AI annotation or manuscript revision occurred. Existing tracked A/B evidence and all frozen files remain unchanged.

Only this approval archive and blocked-preflight metadata are to be committed and pushed. Stop for the author's decision on the narrowly scoped Stage 1 interface repair before any scientific work.
