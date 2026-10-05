# Experiment D Stage 1: training and model-registry completion

This is a provenance/accounting report, not scientific effect analysis. All 25 frozen fits completed normally in the authorized order. The registry was created only after fit 25's normal terminal. This document records the pre-publication audit at ledger event 471; the subsequent [remote verification report](../../artifacts/research/reviewer_round2_experiment_d_stage1_training_remote_verification_v1.json) records the freeze commit and REMOTE event without rewriting this report.

## Authority and preservation

Accepted baseline: `552a74a1c8578c8c1fcd67883aa47c0cd8385c6b`. All training ran at `cb8f2ac42113a1283e4d2180ca210394b6aaa5f7`, which matched live private `research/main`. Stage 1 authority SHA256: `f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420`. The narrower training continuation allowed only D1 training, D2 augmented training, registry creation, and registry provenance verification. Historical broader permissions were not exercised.

The exact accepted TRAIN/VALIDATION seal is unchanged:

| File | SHA256 |
| --- | --- |
| records.json | `81da0d4808c58ab0774a4f3939da289c1ef7e7fc302839dd1ff9709ab4b591f2` |
| seal_audit.json | `ee317ab8f47461627666ec6cf9f7ce37c565e6bcaf7f28492dcb70cd981dd1f2` |
| stage1_audit.json | `28237594a86c1583d45c1797613e80c3de837a8013e7c1ad3c906d8a527f8277` |

The accepted corpus contains 130 source clusters and 520 eligible records (400 TRAIN, 120 VALIDATION); no common exclusions. Preflight rehashed all 2,210 bound source files (58,054,074,699 bytes), all source/assets, package versions, original reference checkpoints, and ImageNet initialization. All 895 pure/synthetic checks in 33 suites passed before fit 1. No scientific model was constructed during preflight.

Source 14128 remains **RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN**. Its original exit and reap remain `UNKNOWN_NOT_DURABLY_RECORDED`; no original outer terminal, exit code, or wall time has been invented. The original scientific bytes were reused without regeneration. Recovery amendment SHA256: `343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c`; adoption SHA256: `950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe`. Every new ledger event binds the recovery adoption. Frozen input artifacts, historical Experiments A/B, and the manuscript remain unchanged.

## Per-fit accounting and checkpoint selection

All rows have exactly 12 epoch records, child exit 0, parent reap, complete input/initialization/witness bindings, and a normal COMPLETE terminal. Each D1 fit has 156 optimizer updates; each D2 augmented fit has 792. D1 selection is the earliest strict minimum clean-validation mean unweighted cross entropy; D2 selection is earliest strict-best clean-validation macro recall. These are selection metadata, not cross-model scientific results. Training wall time comes from trainer provenance; outer wall time comes from the parent terminal and is a distinct measurement.

| Order | Cell | Seed | Terminal | Selected epoch | Training wall (s) | Outer wall (s) | Selected checkpoint SHA256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | P0 | 42 | COMPLETE | 12 | 252.441 | 514.753 | `7cad7820d677d054a4467dc08f7307293ac9b11379a313260abbf1cde037d360` |
| 2 | P1 | 42 | COMPLETE | 12 | 118.926 | 350.004 | `d37700bb4acc3c72102a0c9a358656745e0ebb3f4d3f70e9610f8337e0a009a3` |
| 3 | V0 | 42 | COMPLETE | 5 | 236.252 | 420.018 | `c8cf40712c1540c2f59830e2ea6d586d25c7353fe172c3cfe5ff5dc89b38638d` |
| 4 | V1 | 42 | COMPLETE | 5 | 220.427 | 449.184 | `dfcc6c671b9afd2cfc2bfd9397963c0b92cfbf87f23cd3ba97b57f46e08b03f7` |
| 5 | P0 | 123 | COMPLETE | 12 | 162.174 | 326.341 | `c8fc4ccbc33e8f9ac04a62c9607c8e50f72cc20706398b0ab4baebfe41f3c121` |
| 6 | P1 | 123 | COMPLETE | 12 | 254.166 | 478.866 | `29f3786215879d8f6e72313502d7ccbeba62dc5b956bd7633b62a9b9da4f88b7` |
| 7 | V0 | 123 | COMPLETE | 4 | 209.707 | 393.296 | `24724ee0ebdb89a1609a23f734c8257ac5a7f91537409b3296d32f17d31b6011` |
| 8 | V1 | 123 | COMPLETE | 6 | 238.884 | 433.797 | `f37b5ad20b6a049b670d9163013ce47849c04037610c8b204b5a8e5d155484b5` |
| 9 | P0 | 2026 | COMPLETE | 12 | 178.488 | 435.771 | `416583b5322ae7975b8726d021bf5b20c7d965b95a1e7b92e506be18780b64bc` |
| 10 | P1 | 2026 | COMPLETE | 12 | 180.732 | 379.299 | `c178b593fdbf9256475fcfe9a8d0a96d91dab4ebd2ba80790d1172441e706208` |
| 11 | V0 | 2026 | COMPLETE | 7 | 185.033 | 387.974 | `9570a7e3f2001e92e859628ffb51847046fa0846efdda35040a682ac0bf62b6f` |
| 12 | V1 | 2026 | COMPLETE | 7 | 197.573 | 412.888 | `d2ea9ababc9f76755912c6e735b8fe29365522c9e4caac938be7553b4f384601` |
| 13 | P0 | 3407 | COMPLETE | 12 | 182.373 | 396.251 | `aec806b9094175cc0e979e9eded1fdfc96493d07f1e3dfe032d7a8121db5cef1` |
| 14 | P1 | 3407 | COMPLETE | 12 | 195.967 | 397.921 | `d440913f38d84f298bd0193fc4192ca7b101d8cdfb3c5e6d52a039086d78901f` |
| 15 | V0 | 3407 | COMPLETE | 5 | 247.843 | 465.070 | `89ae2f260d7b1546c7f85d6e8d9467cd9681bf7f1497f70b529858b91104d348` |
| 16 | V1 | 3407 | COMPLETE | 5 | 177.137 | 461.863 | `32c941c64d8dda64167eb333b465911fffcc3f61d9397b87cf4281e2293e12ad` |
| 17 | P0 | 7777 | COMPLETE | 12 | 226.469 | 437.931 | `be91995a07176593297a8eb74c8eb2e8f4ab2822e452016e7b0f25d632524530` |
| 18 | P1 | 7777 | COMPLETE | 12 | 167.529 | 398.228 | `a069a970e9f64dc0c9cb14151e86e7b4e75ab9ba5c6bb55b5cb54e04366fde69` |
| 19 | V0 | 7777 | COMPLETE | 3 | 145.935 | 317.877 | `84dd5eec4195d8b36eeada9394357a4aa789163635cbd01dbd6e952788c63fa4` |
| 20 | V1 | 7777 | COMPLETE | 8 | 127.848 | 340.026 | `812489e1e0c982d4d33feda5b779ffc56f5adcdbddeb807cb073f6a41d8b99b0` |
| 21 | D2_augmented | 42 | COMPLETE | 2 | 318.723 | 456.121 | `a4a6e6b2048910ac1ee3f1b75a0bb132a6e322a7fe96c4a743656b6082066aab` |
| 22 | D2_augmented | 123 | COMPLETE | 2 | 310.402 | 399.193 | `22333d00b36d76ed6a0a14866ea73fb62b4313d2ee9458c66711b071f7a56b98` |
| 23 | D2_augmented | 2026 | COMPLETE | 2 | 314.782 | 403.290 | `6c4dc062ec0be1e6c1004f537eafa6746ab5f518877c0929ee1b77b7ab328f6a` |
| 24 | D2_augmented | 3407 | COMPLETE | 2 | 308.374 | 391.363 | `40183b1794f7c0882d71c05a74de7c5a934822a928a964973472753a635d6f50` |
| 25 | D2_augmented | 7777 | COMPLETE | 2 | 433.743 | 519.583 | `62481e6bb3a2f3c546be65c15269bcdb491cfddc71d3da04d41def7f69ec3100` |

## Matched initialization and augmentation witnesses

Actual pre-epoch initialization tensor hashes were recorded. All four D1 cells for each seed have identical corresponding shared tensors; P0/P1 heads match, V0/V1 heads match, and the seven-versus-two output difference is preserved. Each actual D1 worker trace verifies 6,240 calls (400 TRAIN + 120 VALIDATION across 12 epochs). Each P1/V1 trace contains 4,800 matching augmentation calls. Validation remained clean; observers consumed no shared RNG and constructed no extra models.

| Seed | Shared tensors | P heads | V heads | P1/V1 common draws | Full initialization witness SHA256 |
| --- | --- | --- | --- | --- | --- |
| 42 | PASS | PASS | PASS | PASS | `ad6143db07a561508975eb4e3827c9a61e284aeba6e4005810996b5c245311c6` |
| 123 | PASS | PASS | PASS | PASS | `5682abb1eff4d142fd57b471c1a63f70cbb35b391aafb9adba366d60ad032fc9` |
| 2026 | PASS | PASS | PASS | PASS | `ace282aedfd4156653e3a406808036f1d72a8ac295750e4baf49a2de9f4b664b` |
| 3407 | PASS | PASS | PASS | PASS | `34223dc77887cbc2d6343b96578f9fb50753a8bb6832c893f97094dd39ed0a9a` |
| 7777 | PASS | PASS | PASS | PASS | `33c0072c52a1571cc42e28f3914dfdb0ed9cb675c075d6d5436ae2c934e22c0c` |

All five D2 augmented fits pass actual command-variant common-draw verification. The unchanged original D2 corpus contains 8,382 TRAIN and 2,121 VALIDATION records. Original text, split, corrected train-only class weights, architecture and recipe were preserved; the only intended scientific change is `mise-D-photo-v1` augmentation. No original non-augmented model was retrained.

The unchanged augmentation contract is application probability 0.8; brightness Uniform[0.8,1.2], contrast Uniform[0.7,1.3], saturation Uniform[0.8,1.2], all three PIL ImageEnhance operators in randomized order. Native decoded RGB is augmented before bilinear 128×128 resize and ImageNet normalization. No geometric/blur/noise/hue transforms. Keys are `mise-D-photo-v1|fit_seed|epoch|sealed_decoded_image_sha256`, first eight SHA256 bytes interpreted big-endian. Matching P1/V1 and same-image D2 command records use identical draws.

## Registry and retention

Registry: [model_selection_registry.json](../../artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json), SHA256 `8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d`, 1,751,902 bytes. Exactly 25 SCIENTIFIC entries and five FROZEN_ORIGINAL_REFERENCE entries are present. All required direct architecture, initialization, augmentation, recipe, complete history, selection, checkpoint, trainer, runtime and normal-terminal fields passed both primary and independent read-only validation. All selected checkpoint bytes and 300 epoch records verified. No partial registry, extra fit, or unregistered output was found. The exact model namespace has 542 files including the registry.

The [checkpoint inventory](../../artifacts/research/reviewer_round2_experiment_d_stage1_training_checkpoint_inventory_v1.json) binds all 191 local checkpoint files (8,737,816,207 bytes), including every strict-improvement checkpoint and every canonical selected checkpoint; it also binds the five unchanged original references. Checkpoint payloads are retained locally, not added to Git. No checkpoint was deserialized by the publication audit. Off-host backup is **NOT VERIFIED**.

The [machine-readable completion report](../../artifacts/research/reviewer_round2_experiment_d_stage1_training_completion_v1.json) binds all per-fit evidence, full initialization summaries, resources, input seals, and the live preflight. The registry freeze and subsequent barrier archival use separate commits to avoid self-referential commit claims.

## Counts, operational disclosure, and resources

Assigned 25; ordinary completed 25; scientific-fit technical failures 0; retries 0; replacement fits 0; extra fits 0. All training child/worker PIDs and process groups were absent in the final audit. Registry creation also exited 0 and was reaped normally.

One [prelaunch orchestration incident](../../artifacts/research/reviewer_round2_experiment_d_stage1_training_prelaunch_controller_incident_v1.json) occurred before fit 2 received any claim or process launch: an inline controller used a nonexistent constant. The ledger remained at 396 with only fit 1 complete; no fit-2 assignment, model output, or worker existed. Correcting the inline constant did not modify frozen sources or retry a scientific fit. This incident is disclosed separately from scientific-fit failures.

Starting free disk: 309,732,673,847,296 bytes. Post-training inventory free disk: 309,401,088,950,272 bytes at 2026-10-05T15:16:13.022660+00:00. These are shared-filesystem free-space readings, not job-local consumption, quota, or backup guarantees. New scientific checkpoint payload: 8,737,816,207 bytes. GPU: NVIDIA H100 NVL MIG 3g.47gb, 49,794,777,088 bytes total memory; CUDA 13.0. Peak GPU memory was not measured. Backup status: `OFFHOST_BACKUP_NOT_VERIFIED`.

## Explicit stop boundary

Zero final-test sources attempted; zero final-test model inference; zero D2 scientific closed-loop episodes; zero D1/D2 scientific effect analyses; zero D3 model-policy projections; zero manuscript changes. No contrast-response inference, annotations, Experiment C, or second-task execution. No final-test images, labels, snapshots, metadata or outcomes were accessed. Registry publication grants no authority for those later operations. After the exact remote registry barrier and its archival, STOP for author review.
