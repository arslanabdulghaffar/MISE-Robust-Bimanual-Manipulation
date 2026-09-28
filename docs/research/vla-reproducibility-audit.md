# VLA progress/skill gate: split and training-integrity audit

## FACT: scope and reproducible split audit

The learned component is a **task-specific vision-language progress/skill gate/selector for bounded bimanual manipulation**. The physical controller and its legal execution order are deterministic and separate. This is not an end-to-end learned motor policy or general language planner.

`scripts/audit_vla_planner_split.py` read the existing `data/vla_planner_v1` records, all stored JPEGs, and the source demonstration manifest/summary without regenerating anything. Its machine-readable result is `artifacts/research/vla_split_audit.json`. Source `records.jsonl` SHA-256 is `15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82`; source `metadata.json` SHA-256 is `41d004c068d78905ab3c8cf222205915a1da69962df5bb69f5aba6f7c2558e91`.

| Split | Planned trajectories | Represented successful trajectories | Image/text examples | Unique JPEG paths | Unique JPEG SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | 20 | 20 | 8,382 | 2,794 | 2,794 |
| Validation | 5 | 5 | 2,121 | 707 | 707 |
| Test | 5 | **4** | 1,665 | 555 | 555 |
| Total | 30 | **29** | 12,168 | 4,056 | 4,056 |

Test trajectory `test-62001` failed source collection with an unreachable grasp pose and was omitted because the VLA builder reads only successful demonstrations. The represented test IDs are `test-62000`, `test-62002`, `test-62003`, and `test-62004`. Thus **1,665 test records are not 1,665 independent tests, nor five independent test trajectories**. Each of 4,056 images intentionally has three distinct command variants (`full_task`, `matching_skill`, `blocked_skill`) inside its own split. Examples per trajectory and every trajectory's class counts are saved in the JSON audit.

All three pairwise split comparisons found **zero** common trajectory IDs, seed IDs, exact image paths, exact JPEG SHA-256 hashes, image-path/command pairs, and image-hash/command pairs. No duplicate JPEG hash occurred even within a split. The builder inherits the source record's whole-episode split before deriving any frames, so near-adjacent frames of a *single trajectory* cannot cross splits. Exact hashing cannot exclude visually near-identical frames from **different** trajectories; this audit makes no perceptual-near-duplicate claim.

| Class | Train | Validation | Test |
| --- | ---: | ---: | ---: |
| 0 WAIT/BLOCKED | 2,794 | 707 | 555 |
| 1 drawer+mug | 880 | 220 | 176 |
| 2 plate | 760 | 190 | 152 |
| 3 spoon retrieval | 1,120 | 280 | 224 |
| 4 handoff | 600 | 150 | 120 |
| 5 spoon right | 1,068 | 284 | 206 |
| 6 fork left | 1,160 | 290 | 232 |

The class proportions are close across represented trajectory splits (class 0 is exactly one-third by construction; class 4 is about 7.1–7.2%), but this reflects near-identical task scripts and does not make the small trajectory sets statistically independent at the frame level.

## FACT: pipeline and 15 requested checks

1. **Trajectory-level split:** Yes. `scripts/collect_full_task_data.py` assigns 20/5/5 whole episodes before collection; `scripts/build_vla_planner_dataset.py` propagates each successful source episode's split to every derived image/command record.
2. **Trajectory in multiple splits:** No in the current manifests/records; zero trajectory-ID and seed overlap.
3. **Same-trajectory near-adjacent frames crossing splits:** No, because entire trajectories remain in one split. Different-trajectory perceptual similarity was not measured.
4. **Same-image command variants crossing splits:** No. All three command variants use the same path inside one split; exact path/command and hash/command overlaps are zero.
5. **Duplicate image hashes across train/validation/test:** None. All 4,056 stored JPEG SHA-256 hashes are distinct.
6. **Class balance:** Similar proportions across splits, as tabulated above, but examples are clustered within only 20/5/4 represented trajectories.
7. **Independent trajectories:** 20 train, five validation, **four test**, not five test.
8. **Checkpoint selection:** `scripts/train_vla_planner.py` saves the earliest epoch that strictly improves validation **macro recall**, with a 12-epoch default budget. The existing checkpoint reports best epoch 2 and validation macro recall 1.0. Its SHA-256 is `d0666bf0a1c1ab147e42e0e02504fd03556e80fe0aa29f428e132e9febe41fa9`. The model has 11,415,623 trainable parameters.
9. **Test use during selection/training:** No explicit test-loader call chooses the checkpoint. **However, the training script reads `metadata.json` global class counts to weight cross-entropy; those counts include test labels (and validation labels). This is test-label contamination of the training objective.** The preexisting checkpoint and its 100% test/causal scores therefore cannot be treated as derived from an entirely isolated test set. The same test results have also already been inspected in prior work, so it is not a pristine new confirmatory holdout.
10. **RNG seeds:** Python `random`, NumPy, Torch CPU, and all CUDA devices are seeded with the CLI seed. The code does not provide an explicit `DataLoader` generator or worker seeding function.
11. **CUDA determinism:** Relevant on the available NVIDIA H100 NVL. The current code does not enable deterministic algorithms or cuDNN deterministic mode; runtime inspection showed both disabled. `cudnn.benchmark` was false. Bitwise reproducibility is not established.
12. **What different seeds vary:** Initialization, minibatch shuffle, and dropout can vary. Image preprocessing is deterministic resize/normalization; the current pipeline has **no random augmentation**, so no augmentation randomness can vary. The fixed manifest does not change with a training seed.
13. **Causal evaluator population:** `scripts/evaluate_vla_planner_causal.py` loads only records marked `test`, i.e. 1,665 examples from the four represented trajectories.
14. **Visual intervention:** The dedicated evaluator substitutes an image from an explicitly **different execution phase** while retaining the broad command and original target. This avoids the naive adjacent/within-phase roll used only by the older training script's validation diagnostic. The visual score is an intervention sensitivity diagnostic, not a causal generalization claim beyond this bounded dataset.
15. **Closed loop and DAG:** `scripts/evaluate_vla_guided_full_task.py` loads the learned gate and supplies predictions to `FullTaskController`; `validate_full_plan` checks the registered plan. The model can authorize the expected phase or identify the latest completed visual phase, after which the legal successor executes. It cannot launch arbitrary motor skills; the deterministic controller, adaptive recovery, and independent physical evaluator remain separate.

The single existing checkpoint's saved causal report gives normal test accuracy 1.0, different-phase-image accuracy 0.0 on 555 broad-command records, and matching/blocked/paired-command accuracies 1.0 on 555 same-image pairs. Those are **frame/image-level** measurements on four represented test trajectories from one trained checkpoint, not five-seed robustness evidence.

## RISK and decision before training

The split is intact under exact identity checks, but **the current training pipeline is not clean enough to execute the five-seed study unchanged**. First compute loss weights from train records only, ensure no test-derived metadata enters training, and add explicit reproducibility controls. Do not alter or regenerate the fixed split. Record the final corrected training-code hash before the first run. The prior test inspection and success-conditioned four-trajectory test set remain limitations even after that fix; five model seeds would measure retraining sensitivity on a known, narrow test distribution, not fresh-distribution generalization. No training or closed-loop run was started during this audit.

## PROPOSED frozen next protocol and runtime

`eval/research/vla_reproducibility_five_seed_protocol.yaml` fixes training seeds **42, 123, 2026, 3407, 7777**, dataset hashes and split, architecture, 12 epochs, batch size 128, AdamW learning rate 2e-4 and weight decay 1e-4, cosine schedule, validation-macro-recall checkpointing, train-only class counts, and the held-out causal tests. It explicitly blocks execution until the training-integrity corrections are implemented and verified. Per-run outcomes must include checkpoint SHA-256, best/final validation, test accuracy and macro metrics, per-trajectory metrics, causal interventions, wall time, device, and parameter count. Report mean and sample standard deviation across model seeds while retaining four as the test-trajectory denominator.

The current H100 is visible, but no historical training log isolates wall time. A **planning allowance, not a measured estimate**, is 20–60 minutes total for five 12-epoch trainings plus 10–30 minutes total for five offline causal evaluations, excluding implementation, reruns, and any deterministic-kernel slowdown. Each training entails about 66 minibatches per epoch (792 per run). Closed-loop evaluation should **not** follow automatically: after inspecting the five offline results, separately preregister fresh matched seeds, recovery mode, per-checkpoint episode count, rejection/failure definition, success metric, and aggregation before spending simulator time.
