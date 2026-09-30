# Useful-veto image-only panel: completed prerequisite

Date: 2026-09-30. Experiment A only. This record is not a monitoring-efficacy result.

## FACT

The successful synthetic V2 preflight and training implementation were committed and pushed at `3ec4bc49f0715bd913b4b96f89703e918294e865` before training. All five fits used that exact source/configuration/preflight ledger. The original failed identity-check report remains preserved; the identity correction and successful preflight are documented in [the resumption audit](useful-veto-preflight-resumption.md).

Each fit used the unchanged six-class image-only recipe: 11,376,198 trainable parameters, 12 epochs, 264 optimizer updates, original trajectory splits, and earliest strict-best validation macro recall. All five canonical checkpoints were sealed before held-out inference. No study environment or study image was used.

| Fit seed | Selected epoch | Validation correct / images | Test correct / images | Training-loop seconds |
| --- | ---: | ---: | ---: | ---: |
| 42 | 2 | 707 / 707 | 555 / 555 | 138.400 |
| 123 | 4 | 707 / 707 | 555 / 555 | 53.799 |
| 2026 | 2 | 707 / 707 | 555 / 555 | 61.330 |
| 3407 | 2 | 707 / 707 | 555 / 555 | 54.208 |
| 7777 | 2 | 707 / 707 | 555 / 555 | 55.767 |

All selected validation confusion matrices reproduced exactly before test evaluation. Test accuracy, macro recall and macro F1 are each 1.0 for every model (finite-panel mean 1.0, sample SD 0, range 1.0–1.0). These are descriptive fitted-model summaries, not environment-population confidence intervals.

The 555 test images represent four success-conditioned trajectories from the original allocation of five; failed source `test-62001` contributes no images. Phase supports are 88, 76, 112, 60, 103 and 116. Training uses 2,794 unique images and validation 707, preserving the audited total of 4,056 unique images.

The panel launcher took 402.636 seconds. Its timing includes orchestration beyond the per-fit training-loop timers. The held-out evaluation timer was 73.097 seconds; hashing/import/setup outside that recorded timer are not included. Evaluation used FP32 without autocast; the separately frozen study runtime uses CUDA BF16.

## Provenance

- [Sealed panel and all five checkpoint hashes](../../artifacts/research/useful_veto_image_only_panel.json).
- [Held-out ordered predictions, split identities, confusion matrices and metrics](../../artifacts/research/useful_veto_image_only_heldout.json).
- [Pre-training panel plan](../../artifacts/research/useful_veto_image_only_panel_plan.json).
- Each `artifacts/models/reviewer_useful_veto_v1/image_only/seed_<seed>/` contains the committed canonical `checkpoint.pt`, training plan, all twelve epoch JSON logs and complete training provenance. Earlier improving checkpoint payloads remain local; they are not additional selected study models. Their hashes remain in the immutable training records.

## INFERENCE / LIMITATION

Perfect active-phase classification on this narrow success-conditioned split does not establish detection of physically invalid continuation states, closed-loop reliability, recovery benefit or language usefulness. This task-aligned image-only progress reference differs from the original multimodal training objective and sampling/update schedule; it is not a controlled same-objective modality ablation. All five models remain in the study regardless of later monitoring performance. No further fitting, calibration or checkpoint selection is authorized.
