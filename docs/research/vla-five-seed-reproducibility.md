# Five-seed reproducibility of the task-specific VLA progress/skill gate

## FACT: frozen implementation and population

The corrected trainer (`scripts/train_vla_planner.py`, SHA-256 `94747d39efe1edc4678eb6d7f3ce0b3531bd60e33754d391426719b8c15de4fa`) and fixed evaluation tools were committed as `59403dc`; the ready five-seed protocol was committed as `34e0084`, both before any study seed ran. The train/validation/test record split was not regenerated or changed (`records.jsonl` SHA-256 `15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82`). Train-only class counts were `[2794, 880, 760, 1120, 600, 1068, 1160]` for every run. Global metadata class counts were **not** read into the loss or model-selection decisions; the metadata file was hashed for provenance only. The historical test-contaminated prototype checkpoint remains at `artifacts/models/vla_planner_v1/checkpoint.pt`, unchanged (SHA-256 `d0666bf0a1c1ab147e42e0e02504fd03556e80fe0aa29f428e132e9febe41fa9`).

Five distinct seeds, **42, 123, 2026, 3407, 7777**, each ran the same ResNet18 ImageNet-initialized visual encoder, text embeddings and fusion MLP (11,415,623 trainable parameters), 12 epochs, batch 128, AdamW learning rate 2e-4 and weight decay 1e-4, cosine schedule, no random augmentation, and weighted cross-entropy from train-only counts. Python, NumPy, Torch CPU/CUDA, and data-loader generators/workers were seeded. `torch.use_deterministic_algorithms(True)`, cuDNN deterministic mode, and `CUBLAS_WORKSPACE_CONFIG=:4096:8` were enabled on an NVIDIA H100 NVL MIG 3g.47gb. The non-study seed 99991 passed two one-epoch smoke runs with identical train loss, validation metrics, tensors, and checkpoint SHA-256. Every study run completed all 12 epochs; the **earliest maximum validation macro-recall epoch** selected its checkpoint. No test result selected a checkpoint or changed a hyperparameter.

The fixed test split contains **1,665 image/command records from only four represented independent trajectories**, IDs 62000, 62002, 62003, and 62004. Source trajectory 62001 failed collection and was absent. The same test split had already been inspected in the historical prototype study. The machine-readable aggregate, including per-class confusion matrices and all per-trajectory results, is `artifacts/research/vla_five_seed_reproducibility.json`.

## FACT: per-seed held-out and causal results

All values below are fractions; `visual` shows normal broad-command accuracy / different-phase-image accuracy / drop. `language` shows matching / blocked / paired command-switch accuracy.

| Seed | Best epoch | Best/final val macro recall | Test accuracy / macro recall / macro F1 | Visual | Language | Train wall s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | 2 | 1.0 / 1.0 | 1.0 / 1.0 / 1.0 | 1.0 / 0.0 / 1.0 | 1.0 / 1.0 / 1.0 | 311.36 |
| 123 | 3 | 1.0 / 1.0 | 1.0 / 1.0 / 1.0 | 1.0 / 0.0 / 1.0 | 1.0 / 1.0 / 1.0 | 292.19 |
| 2026 | 2 | 1.0 / 1.0 | 1.0 / 1.0 / 1.0 | 1.0 / 0.0 / 1.0 | 1.0 / 1.0 / 1.0 | 191.34 |
| 3407 | 2 | 1.0 / 1.0 | 1.0 / 1.0 / 1.0 | 1.0 / 0.0 / 1.0 | 1.0 / 1.0 / 1.0 | 213.93 |
| 7777 | 2 | 1.0 / 1.0 | 1.0 / 1.0 / 1.0 | 1.0 / 0.0 / 1.0 | 1.0 / 1.0 / 1.0 | 165.04 |

Across the **five model seeds**, best and final validation macro recall, test accuracy, test macro recall, test macro F1, normal full-task accuracy, visual causal drop, matching-command accuracy, blocked-command accuracy, and paired command-switch accuracy were each **mean 1.0 ± sample SD 0.0** (range 1.0–1.0). Different-phase-image accuracy was **0.0 ± 0.0**. The confusion matrix for each checkpoint is perfectly diagonal on these 1,665 correlated records. The frozen causal evaluator used 555 broad-command visual interventions and 555 same-image language pairs per checkpoint, drawn only from the four represented test trajectories. It did not use the old adjacent-image roll as primary evidence.

For **each of the five checkpoints**, normal test accuracy, macro recall, and macro F1 were 1.0 on every represented trajectory separately: 62000 (414 records), 62002 (414), 62003 (372), and 62004 (465). These four trajectory results, not the 1,665 records, are the meaningful independent test-unit count. The saved aggregate retains full per-class and per-trajectory metrics.

Training wall time was **234.77 ± 63.93 s** per model (sample SD; range 165.04–311.36 s), totaling **1,173.87 s** over five trainings. Normal-test evaluation took **5.96 ± 0.47 s** per checkpoint, and the causal evaluator **7.34 ± 0.16 s** per checkpoint, totaling 29.78 s and 36.68 s respectively. These timings describe this H100 MIG environment, not robot execution latency.

| Seed | Validation-selected checkpoint SHA-256 |
| ---: | --- |
| 42 | `0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6` |
| 123 | `8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347` |
| 2026 | `6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98` |
| 3407 | `aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5` |
| 7777 | `1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22` |

The checkpoints are in `artifacts/models/vla_planner_multiseed/seed_<seed>/checkpoint.pt`; each directory also contains training provenance, normal-test metrics, causal metrics, and evaluation timing. The aggregate validates their hashes and shared training/dataset fingerprints.

## INFERENCE and limitations

The defensible conclusion is: **this task-specific learned progress/skill gate is stable across five stochastic training runs on the fixed bounded dataset**. The identical offline and intervention scores do not establish broad vision-language understanding, general manipulation, learned low-level control, or real-hardware performance. Five model seeds are repeated fits to the *same* 20 training, five validation, and four represented test trajectories; neither model seeds nor adjacent frames/three command variants should be treated as independent task trials. The previously inspected, success-conditioned four-trajectory test set is not a pristine final generalization holdout. The visual intervention tests phase sensitivity within this restricted distribution; it is not a guarantee of robust behavior under novel objects, scenes, or instructions. Strict determinism passed the local smoke test, but bitwise reproduction across different hardware/software versions is not claimed.

## PROPOSED next studies (not executed)

For a stronger journal generalization claim, collect a **new preregistered trajectory-level holdout** with an untouched seed block and explicit handling of source-collection failures; do not modify the current fixed split retroactively. Separately freeze a matched closed-loop protocol before simulator work: verify fresh seeds do not overlap prior training/test/evaluation blocks; use the same seeds for all five checkpoints and a deterministic-controller comparator; fix recovery mode, episode budget, independent full-task success and VLA-rejection definitions; record per-seed matched outcomes, failures, recovery, and timing; and aggregate with trajectory as the unit rather than treating model seeds as new task scenes. No closed-loop evaluation was started in this phase.
