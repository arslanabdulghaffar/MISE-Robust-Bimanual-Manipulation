# Phase 3A: preregistered fresh trajectory-level VLA holdout

## FACT

The protocol in `eval/research/vla_fresh_holdout_protocol.yaml` was committed and pushed as `59fcf53` **before** source collection. It fixed source seeds 8001–8025, the existing table-setting scene and collector, 10-observation sampling stride, three command variants per image, seven labels, five checkpoint hashes, unchanged causal interventions, and the analysis rules. No checkpoint was retrained or selected on the fresh set. The source collector wrapper was committed as `ac38e24` before collection. The original VLA records and frozen checkpoint hashes were rechecked during analysis.

All **25 planned independent source trajectories** were attempted with no replacement. **24 succeeded** and **24 are represented** in the VLA holdout. Seed **8024 failed independent full-task verification** after 1,234 recorded observations; its source outcome and 124 otherwise usable sampled frames were retained, but it contributes **zero** VLA examples because the unchanged builder includes only successful source demonstrations. The 25 source attempts took **22,853.87 s (6.35 h) summed wall time**. The separate test-only dataset contains **10,080 image/command records**, **3,360 unique JPEGs**, and three command variants per image, with no train or validation records. The original dataset was not modified.

The structured audit is `artifacts/research/vla_fresh_holdout_audit.json`. It includes per-source outcomes, per-trajectory and per-class counts, command-variant counts, every fresh image path's SHA-256 and every JPEG SHA-256. Exact overlap against **all original train/validation/test records** was zero for trajectory IDs, image paths, path hashes, JPEG hashes, and image-hash/command pairs. Exact hashing cannot exclude perceptual near-duplicates.

Each checkpoint was evaluated on the same **24 represented trajectory units**. Frames and the three commands sharing each image are correlated examples, not 10,080 independent task trials. Per-trajectory metrics, failures by true class, all five confusion matrices, causal outcomes, runtime, and future figure-panel arrays are in `artifacts/research/vla_fresh_holdout_five_seed.json`.

| Training seed | Record accuracy | Macro recall | Macro F1 | Perfect trajectories / 24 | Normal eval s | Causal eval s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | 97.331% | 96.329% | 96.923% | 0 | 12.50 | 19.94 |
| 123 | 97.341% | 96.341% | 96.933% | 0 | 7.26 | 20.47 |
| 2026 | 97.341% | 96.341% | 96.933% | 0 | 7.36 | 21.48 |
| 3407 | 97.341% | 96.341% | 96.933% | 0 | 7.35 | 23.50 |
| 7777 | 97.312% | 96.314% | 96.905% | 0 | 7.31 | 22.33 |

Across the **five model seeds**, record accuracy was **97.333% ± 0.013 percentage points sample SD**; macro recall was **96.333% ± 0.012 points**, and macro F1 **96.926% ± 0.013 points**. Separately, the mean of each trajectory's accuracy across models ranged from **96.860% to 97.749%** across the **24 trajectories**, with trajectory-wise mean **97.330%** and sample SD **0.285 percentage points**. No represented trajectory was perfectly classified by any model: **0/24** per model, Wilson 95% interval **[0%, 13.80%]** for the trajectory-perfect proportion. This interval is across trajectories, not 120 independent model×trajectory trials.

Across model seeds, mean per-class recall for labels 0–6 was **99.161%, 100%, 94.737%, 96.429%, 87.500%, 99.954%, 96.552%**, respectively. The spoon-handoff class (4) was weakest; each model missed four class-4 records per trajectory. The aggregate preserves all per-class precision/F1 and true-row/predicted-column confusion matrices. Similar failures across many trajectories suggest a systematic phase-specific limitation, but this is an observation, not an established mechanism.

The unchanged dedicated causal evaluator used only fresh test records, with **3,360** different-phase-image visual samples and **3,360** same-image command pairs **per model**. Across model seeds, normal broad-command accuracy was **96.411% ± 0.027 points**, different-phase-image accuracy **3.244% ± 0.000 points**, and the visual causal drop **93.167 ± 0.027 points**. Matching-command accuracy was **96.429% ± 0.000 points**, blocked-command accuracy **99.161% ± 0.013 points**, and paired command-switch accuracy **96.423% ± 0.013 points**. Normal and causal evaluations summed to **149.50 s** over the five checkpoints on this CUDA machine. The old adjacent-image-roll diagnostic was not used.

The older fixed test split had **four represented trajectories**, was previously inspected, and scored perfectly across the five checkpoints. The fresh result is lower and supersedes any claim of perfect fresh-trajectory generalization. It supports a narrower conclusion: the task-specific progress/skill gate retained high, but imperfect, performance on separately collected trajectories from this bounded task distribution, with strong responses to the prespecified visual and language interventions.

## RISK

This is **in-distribution** evaluation for the same table-setting task and nominal scene jitter, not evidence of broad robotic, arbitrary-scene, arbitrary-language, or general-purpose VLM capability. The validated source controller revision may differ from the controller used to create the original VLA data; the same collection procedure and transformation were used, but source-policy similarity is not identity. VLA examples are success-conditioned and exclude failed seed 8024. Adjacent frames, three commands per image, deterministic controller timing, and trajectories generated by the same policy create dependence and possible repeated-looking boundary cases. No significance test treats frames as independent trajectories.

The raw source `.npz` archives (about 2.6 GB) and fresh JPEGs remain in the ignored local data directories; the pushed research results preserve manifests, records, provenance hashes, and image-hash audit, but a fresh clone will need the corresponding image/archive data to rerun inference or independently rehash pixels.

## PROPOSED — not executed

A controlled OOD VLA protocol is warranted to test whether the observed high bounded-distribution accuracy survives meaningful scene, object, or instruction shifts. The matched closed-loop VLA protocol can be frozen after explicitly choosing its controller interface, intervention conditions, safety stops, and independent trajectory denominator. **Neither OOD evaluation nor closed-loop execution was started in Phase 3A.**
