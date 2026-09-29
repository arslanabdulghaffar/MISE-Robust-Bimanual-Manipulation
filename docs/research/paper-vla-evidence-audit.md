# VLA evidence audit for paper synthesis

Synthesis-only audit of research HEAD `c8e921a` (Phase 5 complete). This document covers evidence-matrix topics I–N and the VLA-specific boundary of topic O. It does not supersede, alter, or rerun any experiment. Paths below are repository-relative; selectors identify saved JSON fields, not new measurements. Percentages are reported on a 0–100 scale; a difference between percentages is a percentage-point (pp) difference.

## 1. Evidence lineage and independent units

| Evidence | Frozen protocol / method | Main saved evidence | Correct unit and dependence |
|---|---|---|---|
| I: split audit and correction | `scripts/audit_vla_planner_split.py`; corrected `scripts/train_vla_planner.py`; `docs/research/vla-reproducibility-audit.md` | `artifacts/research/vla_split_audit.json` | Original source trajectory; three correlated command records per stored image. Exact identity separation does not establish perceptual independence. |
| J: corrected five-seed reproducibility | `eval/research/vla_reproducibility_five_seed_protocol.yaml`; `scripts/evaluate_vla_planner_test.py`; `scripts/evaluate_vla_planner_causal.py` | `artifacts/research/vla_five_seed_reproducibility.json`; `artifacts/models/vla_planner_multiseed/seed_*/` | Five training seeds on the same 20 training, five validation, and four represented test trajectories. Five model runs do not create 20 independent test trajectories. |
| K: fresh holdout | `eval/research/vla_fresh_holdout_protocol.yaml`; `scripts/evaluate_vla_fresh_holdout.py` | `artifacts/research/vla_fresh_holdout_audit.json`; `artifacts/research/vla_fresh_holdout_five_seed.json` | 24 represented successful source trajectories from 25 planned; 3,360 images and 10,080 correlated frame-command records per model. Same trajectories evaluated by all five models. |
| L: offline OOD | `eval/research/vla_ood_protocol.yaml`; `eval/research/vla_ood_paraphrases.json`; `scripts/vla_ood_common.py`; `scripts/analyze_vla_ood.py` | `artifacts/research/vla_ood_input_audit.json`; `artifacts/research/vla_ood_five_seed.json`; `artifacts/research/vla_ood_per_condition/*.json` | Same 24 fresh trajectories reused across all conditions and models. 24 new conditions × five models; canonical clean metrics reused, not reevaluated. |
| M: clean closed loop | `eval/research/vla_closed_loop_50_protocol.yaml`; `scripts/run_vla_closed_loop_50.py`; `scripts/analyze_vla_closed_loop_50.py` | `artifacts/research/vla_closed_loop_50.json`; `artifacts/research/vla_closed_loop_50_analysis.json`; `artifacts/research/vla_closed_loop_final_audit.json` | 50 matched environment seeds, seven variants, 350 executions. Five learned checkpoints; not 350 independent environmental replicates. |
| N: targeted contrast closed loop | `eval/research/vla_closed_loop_contrast_protocol.yaml`; `scripts/run_vla_closed_loop_contrast.py`; `scripts/analyze_vla_closed_loop_contrast.py` | `artifacts/research/vla_closed_loop_contrast.json`; `artifacts/research/vla_closed_loop_contrast_analysis.json`; `artifacts/research/vla_closed_loop_contrast_final_audit.json` | 30 matched environment seeds, four variants, 120 executions. Only model seed 2026; no model-seed variation estimate. |

The model is a task-specific seven-class image–text classifier: class 0 is `WAIT_OR_BLOCKED`; classes 1–6 are drawer/mug, plate, spoon retrieval, handoff, spoon placement, and fork placement. The ResNet-18 visual backbone, fixed-vocabulary text embeddings with masked mean pooling, and fusion network total 11,415,623 parameters. `src/mise/learning/vla_planner.py::encode_text` discards token order. The model is not a general-purpose VLM, a learned motor policy, or a generator of arbitrary task graphs. Deterministic symbolic step 7 places the mug in parallel with drawer step 1; it is not an eighth classifier output.

## 2. I — split integrity and historical contamination

`vla_split_audit.json.splits` records:

| Split | Planned / represented trajectories | Frame-command records | Stored images | Represented environment seeds |
|---|---:|---:|---:|---|
| Train | 20 / 20 | 8,382 | 2,794 | 60000–60019 |
| Validation | 5 / 5 | 2,121 | 707 | 61000–61004 |
| Test | 5 / 4 | 1,665 | 555 | 62000, 62002, 62003, 62004 |

There are 12,168 records and 4,056 unique image SHA-256 values overall. Each image has three command records. Test seed 62001 failed source collection and contributes no VLA examples. Test trajectory record counts are 414, 414, 372, and 465; the 1,665 records are not 1,665 independent test scenes.

`integrity_flags` and every list under `overlap` establish disjoint trajectory IDs, environment seeds, exact image paths, exact image SHA-256 values, and image-command pairs across splits. They do not test perceptual near-duplicates or eliminate common scene, simulator, camera, task, collector, or template dependence. Successful-source filtering is explicitly verified, not an accidental disappearance of one trial.

The historical trainer computed inverse-frequency loss weights from metadata class counts covering **all splits**, including held-out test labels. The historical 100% test score is therefore not an uncontaminated held-out claim, even though the trainer did not select epochs using a test DataLoader. The corrected trainer derives counts only from `train_dataset.records`. Train-only counts for labels 0–6 are `[2794, 880, 760, 1120, 600, 1068, 1160]`; compare `train_only_class_counts` with `metadata_global_class_counts`. The old implementation is preserved in Git; `git show 59403dc^:scripts/train_vla_planner.py` exposes the metadata-based path, while the correction is in commit `59403dc`.

The existing test outcomes were already inspected before the correction and five-model study. Correcting the data path removes this specific training leakage; it cannot retroactively make that test set unseen. The frozen fresh holdout is the appropriate subsequent generalization evidence.

Allowed: “We audited exact split identity separation, identified held-out-label contamination in historical loss weighting, corrected it to training-only counts, and evaluated new frozen checkpoints.” Not allowed: “The historical prototype had a clean 100% held-out result,” “No dataset leakage is possible,” or “Image hashes establish independent visual distributions.” Preserve the historical result for provenance, but exclude its accuracy and causal diagnostic percentages from abstract-level performance claims.

## 3. J — corrected five-seed reproducibility

The ready-to-run protocol was frozen at `34e0084`; the corrected trainer fixes deterministic algorithms, worker/loader generators, seed handling, training-only class weights, and strict validation-based checkpoint improvement. All five training runs use the same data and 12-epoch recipe. Best checkpoint epochs for seeds `[42, 123, 2026, 3407, 7777]` are `[2, 3, 2, 2, 2]`. The two identical one-epoch deterministic smoke runs support local repeatability, not bitwise reproducibility across different software or hardware.

`vla_five_seed_reproducibility.json.across_model_seed` reports 100% accuracy, macro recall, and macro F1, each with sample SD 0 across five models. Each model has 1,665 test records from four source trajectories, and each trajectory is perfectly classified. `per_seed[].test.frame_command_metrics` and `.test.per_trajectory` preserve the actual denominators and confusion matrices. Do not accidentally use the later artifact's differently named `per_model_seed` selector here.

The dedicated visual diagnostic uses 555 full-task images per model: normal accuracy 100%, different-phase-image accuracy 0%, and a 100 pp accuracy drop. The same-image language diagnostic uses 555 pairs: matching, blocked-command, and paired-switch accuracies are all 100%. These are controlled dependence diagnostics on the small previously inspected test distribution, not proof of unrestricted multimodal reasoning. They are distinct from the historical training-time adjacent-image-roll diagnostic.

All later VLA studies use the following corrected frozen checkpoints; their identities must not be conflated with the legacy `vla_planner_v1` checkpoint.

| Training seed | Checkpoint SHA-256 |
|---:|---|
| 42 | `0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6` |
| 123 | `8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347` |
| 2026 | `6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98` |
| 3407 | `aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5` |
| 7777 | `1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22` |

Allowed: “Five corrected training seeds reproduced perfect classification on the four represented original test trajectories.” Not allowed: “Five independent datasets show universal 100% generalization,” “Zero model-seed SD means zero uncertainty,” or treating training/evaluation wall times as deployment latency.

## 4. K — fresh successful-trajectory holdout

The protocol was frozen before collection at `59fcf53`; the collection/evaluation implementation followed at `ac38e24`; the completed evidence is preserved at `7e57d3b`. The 25 planned seeds are 8001–8025. Seed 8024 failed collection and is excluded by the previously fixed successful-trajectory builder: it has 1,234 recorded observations, 124 otherwise stride-eligible frames, but zero VLA records. Thus the classification population is **24 successful trajectories**, not all attempted physical executions. Exact path/hash/image-command overlaps with every original split are absent (`vla_fresh_holdout_audit.json.exact_overlap_free`, `.overlap_with_original_all_splits`).

`vla_fresh_holdout_five_seed.json.model_seed_variation` gives:

| Metric | Five-model mean (%) | Sample SD across model seeds (pp) | Denominator per model |
|---|---:|---:|---|
| Frame-command accuracy | 97.333333 | 0.012935 | 10,080 records / 24 trajectories |
| Macro recall | 96.333079 | 0.011560 | Fixed seven classes |
| Macro F1 | 96.925627 | 0.012458 | Fixed seven classes |
| Full-task-command normal-image accuracy | 96.410714 | 0.026620 | 3,360 image records |
| Different-phase-image accuracy | 3.244048 | 0 | 3,360 image records |
| Visual diagnostic accuracy drop | 93.166667 pp | 0.026620 pp | Matched diagnostic records |
| Matching-command accuracy | 96.428571 | 0 | 3,360 same-image command pairs |
| Blocked-command accuracy | 99.160714 | 0.013310 | Same pairs |
| Both commands correct in a pair | 96.422619 | 0.013310 | Same pairs |

Per-model accuracies are 97.331349% (42), 97.341270% (123, 2026, 3407), and 97.311508% (7777). Model-seed SD is not a confidence interval over environments. `trajectory_variation.across_independent_trajectory_mean_accuracy` instead summarizes the 24 trajectory accuracies after averaging the five model scores: mean 97.330029%, trajectory sample SD 0.284916 pp, range 96.859903–97.748918%. This unweighted trajectory mean differs slightly from record-weighted accuracy. A minor historical rounding discrepancy must not propagate: the Phase-3A note prints macro-F1 SD as 0.013 pp, but the saved value is 0.012457661383190135 pp, which rounds to **0.012 pp** at three decimal places. The table above follows the structured artifact; the old note remains unchanged.

No trajectory has every record correct for any model: `trajectory_variation.perfect_trajectory_proportion_per_model` is 0/24 for each model; `.perfect_for_all_five_models` is also 0/24, Wilson 95% interval 0–13.797620%. Do not pool these as 0/120 independent trajectories, and do not call this an estimate of physical task success. Phase-4/5 task success uses a different independent physical endpoint.

Per-class recall reveals a systematic boundary despite the high pooled accuracy. Mean recall for class 4 (handoff) is 87.5%, with 96/768 handoff-labeled records missed by every model; each trajectory contributes four such errors per model. Mean recalls for labels 0–6 are approximately `[99.161, 100, 94.737, 96.429, 87.500, 99.954, 96.552]%`. These are classification patterns, not a demonstrated physical handoff failure mechanism.

Allowed: “Frozen models reached 97.33% mean frame-command accuracy on 24 new successful simulated trajectories in the same task family.” Not allowed: “97.33% task success,” “Generalization to arbitrary new scenes,” or “The tiny training-seed SD establishes a precise environment-level confidence interval.” The collector revision may differ from the original dataset's controller revision, so this is a new-source evaluation under the nominal collection specification, not a controlled test of one isolated distribution change.

Provenance correction: the Phase-3A note's statement that fresh JPEGs remain ignored/untracked is stale. At audited HEAD, `git ls-files data/vla_planner_fresh_holdout_v1/images` contains all **3,360** JPEGs, as corrected by `docs/research/vla-ood-robustness.md`. All five corrected `checkpoint.pt` files are also tracked. Raw rollout archives remain a separate availability question; do not describe the stored classifier dataset as missing.

## 5. L — controlled offline language and visual OOD

The protocol/paraphrases were frozen at `c6a5b78`, evaluator at `c31fbb9`, and the completed study at `bfa24ed`. There are 25 displayed conditions, but only 24 × five = 120 new model-condition evaluations; Phase-3A clean metrics are reused. Every condition uses the same 10,080 records, 3,360 images, and 24 successful source trajectories. The saved ordered raw predictions cover 1,209,600 new model-record evaluations, not that many independent samples.

The following table is descriptive model-seed mean ± sample SD, not a confidence interval. Source: `vla_ood_five_seed.json.conditions[]`, select `.condition.id`, then `.model_seed_variation.accuracy.{mean,sample_standard_deviation}`.

| Family | Mild / set 1 (%) | Moderate / set 2 (%) | Strong / set 3 (%) |
|---|---:|---:|---:|
| Canonical clean | 97.333 ± 0.013 | — | — |
| Language sets | 97.071 ± 0.598 | 91.329 ± 3.729 | 87.855 ± 4.733 |
| Brightness | 97.339 ± 0.040 | 97.365 ± 0.065 | 85.611 ± 5.235 |
| Contrast | 97.369 ± 0.043 | 97.575 ± 0.249 | 60.306 ± 12.502 |
| Gaussian blur | 97.333 ± 0.019 | 97.524 ± 0.116 | 80.067 ± 8.590 |
| Gaussian noise | 97.337 ± 0.022 | 97.337 ± 0.046 | 97.369 ± 0.154 |
| JPEG compression | 97.329 ± 0.018 | 97.325 ± 0.026 | 97.343 ± 0.018 |
| Gray-square occlusion | 97.337 ± 0.009 | 97.202 ± 0.047 | 96.506 ± 0.520 |
| Brightness + language set 2 | 91.343 ± 3.693 | 91.562 ± 3.491 | 78.992 ± 6.695 |

Language set numbers are fixed template sets, **not** calibrated ordered corruption severities. There are 21 distinct templates: three full-task templates and three sets of six skill templates. `vla_ood_input_audit.json.language` reports zero canonical exact-string overlap, 21 distinct ordered-token and token-multiset representations, and no truncation. Sets 2/3 include novel words that collapse to the frozen UNK embedding; the mean-pooling model ignores word order. These observations do not support arbitrary paraphrase understanding, compositional syntax, or semantic invariance.

Visual transformations operate on decoded native RGB256 images before frozen resize to 128. Frozen values are brightness factors 0.85/0.65/0.45; contrast factors 0.8/0.5/0.25; blur radii 0.5/1.5/3.0 pixels; Gaussian noise SD 5/15/30 intensity levels; JPEG qualities 70/40/15; and gray occlusion areas 1/2.5/5%. Noise and occlusion use fixed common random fields/centers across severity for each image. Occlusion preserves the latent label but may remove relevant evidence. The results do not generalize to arbitrary natural lighting, camera pose, unseen objects, occluders, or real-world corruption.

Strong contrast causes a mean 37.027778 pp accuracy drop; accuracy ranges from 48.640873% (seed 3407) to 80.376984% (2026), with macro recall 53.225016% and macro F1 46.337546%. Model 2026 is consequently not representative of the average offline strong-contrast model, although its selection for Phase 5 was user-prespecified rather than an experimental checkpoint search. At strong contrast, mean WAIT recall is 91.595238%, versus support-weighted execution-class recall 44.660714% (`failure_analysis.wait_vs_execution.contrast_strong`). A high aggregate WAIT score does not establish reliable execution authorization.

The five-model mean trajectory accuracy is below 90% for all 24 trajectories under language set 3, strong brightness, strong contrast, strong blur, and the strong combined condition. Thresholds use strict `<`, not `<=`. Averaging across models conceals some checkpoint-specific failures: under language set 2, the number below 90% is 15, 24, 0, 23, and 0 for models 42, 123, 2026, 3407, and 7777, despite no five-model-mean trajectory falling below 90%.

Failure examples are selected by a frozen deterministic rule, not hand-picked image anecdotes: first five record indices per true class from shared five-model errors, otherwise the union. `failure_analysis.shared_errors` is a list keyed by each element's `.condition.id`; it preserves all-five intersections, unions, and the ten pairwise Jaccard comparisons. Shared/union error counts are 256/3,586 (language 3), 1,326/6,737 (strong contrast), and 176/5,870 (strong combined). These sets contain all condition errors, **not necessarily newly induced errors**: clean per-record predictions were not saved, so no exact clean-to-corrupted error-transition analysis is supported.

Allowed: “Controlled perturbations reveal substantial language, contrast, and blur sensitivity within the fixed simulated task, including marked training-seed variation.” Not allowed: “OOD robust,” “Noise robustness proves camera robustness,” “The combined condition establishes statistical interaction/synergy,” or frame-based significance claims. Matched brightness/language/combined differences are descriptive; there is no preregistered interaction test. Small positive accuracy changes under some corruptions do not establish a general benefit from corruption.

## 6. M — matched clean closed-loop compatibility

The runner/protocol/sanity freeze is `e3fdb1e`; analysis implementation `0dcd94d` was developed with synthetic checks during collection, not by changing study outcomes; complete Phase-4 evidence is `8e8de5e`. Seeds 9001–9050 are executed in ungated, oracle, and five learned variants. Every variant uses the unchanged deterministic controller, validated DAG, adaptive bounded recovery, and independent physical endpoint. The oracle supplies the expected phase; it is a structural control, not an independent learned planner.

Every variant succeeds on **47/50 = 94%**, Wilson 95% interval **83.782908–97.938503%**. Each of the ten VLA-versus-control comparisons has matched transitions `[both succeed, control only, VLA only, both fail] = [47, 0, 0, 3]`, effect 0 pp, exact two-sided McNemar p = 1, and Holm-adjusted p = 1 across that ten-test family. The oracle–ungated structural comparison is separate. Select `vla_closed_loop_50_analysis.json.variants.<variant>` and `.paired_comparisons.<vla_seed>_vs_<control>`; the saved individual-variant Wilson intervals are not confidence intervals for a paired effect.

The three common failures are seeds 9004, 9007, and 9043. Every controller reaches all symbolic steps `[1, 7, 2, 3, 4, 5, 6]`; the independent physical handoff predicate remains false (`handoff_phase = awaiting_A`). These are endpoint physical-verification failures, not gate failures. The frozen endpoint logs do not by themselves establish the contact-level cause. Action and post-physics qpos trajectory digests match across all seven variants for every seed; the learned gate therefore preserves observed clean executions, rather than improving them.

All five learned models make the same predictions `[1, 1, 2, 3, 5, 5]` at expected phases `[1, 2, 3, 4, 5, 6]`. Each has 300 decisions: 100 accepted as the currently eligible phase, 200 accepted as the latest completed phase, and zero rejected. In the latter two-thirds, the validated deterministic DAG supplies the successor. “100% gate acceptance” is true; “100% exact next-phase prediction” is false. The gate runs at six new-step boundaries, not continuously during low-level motion or recovery. Class 0 or any other ineligible phase would fail closed; there is no confidence threshold, remapping, or repeated inference to recover a prediction.

Each variant has 52 recovery attempts across 50 episodes, mean 1.04; 48 episodes invoke recovery (two zero, 44 one, four two). These identical counts provide compatibility evidence, not new evidence that VLA improves recovery. Model-seed SD for success rate, rejection rate, decision count, and mean recovery count is zero, but all models share the same environments, controller, and failure cases.

| Model seed | Actual calls | Mean latency (ms) | p50 (ms) | p95 (ms) |
|---:|---:|---:|---:|---:|
| 42 | 300 | 6.777325 | 5.603927 | 6.880167 |
| 123 | 300 | 5.463977 | 5.505707 | 6.691624 |
| 2026 | 300 | 5.497600 | 5.523307 | 6.585263 |
| 3407 | 300 | 5.461833 | 5.502496 | 6.490428 |
| 7777 | 300 | 5.468468 | 5.496721 | 6.554079 |

Source: `.variants.<variant>.decisions.inference_latency_ms`. Latency is synchronized prediction including runtime preprocessing and every actual first call; it excludes rendering/model loading. Quantiles use linear interpolation. The 345.992511 ms first call for seed 42 is retained and affects its mean. Fixed execution order and shared process/device state prevent attributing latency differences purely to training seed. Between-model mean-latency mean ± SD is 5.733840 ± 0.583504 ms; it is descriptive, not five independent hardware benchmarks.

The saved direct-object audit records 1,451,030 before/after-controller checks and zero violations. It observes 28 free-object qpos coordinates before physics, not every possible state write: it excludes the passive drawer joint and cannot detect an intermediate write restored before the check. Privileged state is permitted for read-only independent scoring/integrity, not as a model input. Do not turn this audit into an unrestricted “no simulator-state access” claim.

Allowed: “Across 50 matched nominal seeds, all five learned gates preserved the baseline's 47 successes and three physical failures without gate rejections.” Not allowed: “VLA improved success,” “VLA and baseline are statistically equivalent/noninferior,” “All 350 runs are independent,” or “The learned model selected every next action.” Identical observed outcomes and p = 1 do not prove equivalence.

## 7. N — gate-only contrast translates to a closed-loop failure boundary

The Phase-5 protocol and all prerequisites were frozen at `9a077ac` before study seeds 9101–9130. A separate sanity seed 99993 is not part of the study denominator. The sanity run already showed the strong-contrast rejection; it was retained without tuning. Thus this is a targeted, prospective matched study of a known offline vulnerability, not blind discovery across an unexplored OOD space. Only the user-specified frozen model seed 2026 is evaluated.

Ungated, clean VLA, moderate contrast (factor 0.5), and strong contrast (factor 0.25) each have 30 episodes. Contrast uses the exact original Phase-3B function on a separate native RGB256 gate input; controller localization, verification, recovery, and evaluator cameras are unchanged. No JPEG roundtrip is introduced. Primary success requires controller completion, independent physical success, no controller failure, no direct-object write, and no runner exception.

| Variant | Success | Wilson 95% interval | Episode gate rejection | Recovery attempts |
|---|---:|---:|---:|---:|
| Ungated | 29/30 = 96.666667% | 83.329609–99.409141% | 0/30 | 31 |
| Clean VLA | 29/30 = 96.666667% | 83.329609–99.409141% | 0/30 | 31 |
| Moderate contrast VLA | 29/30 = 96.666667% | 83.329609–99.409141% | 0/30 | 31 |
| Strong contrast VLA | 0/30 = 0% | 0–11.351339% | 30/30 | 0 |

| Preregistered paired comparison | Both succeed / clean only / corrupted only / both fail | Corrupted minus clean | Raw exact McNemar p | Holm p across two tests |
|---|---|---:|---:|---:|
| Moderate versus clean | 29 / 0 / 0 / 1 | 0 pp | 1 | 1 |
| Strong versus clean | 0 / 29 / 0 / 1 | −96.666667 pp | 3.725290298461914 × 10⁻⁹ | 7.450580596923828 × 10⁻⁹ |

Source: `vla_closed_loop_contrast_analysis.json.paired_comparisons.{vla_moderate_vs_vla_clean,vla_strong_vs_vla_clean}`. Exact selectors are `.transition_counts`, `.effect_percentage_points_corrupted_minus_clean`, `.exact_two_sided_mcnemar_p`, and `.Holm_adjusted_p_across_two_primary_comparisons`. The baseline–clean comparison is a separate descriptive diagnostic, not an added member of the primary family.

All 30 strong episodes stop at the fourth decision, simulation time 68.5 s, predicting phase **2** when phase **4** is eligible and phase **3** was last completed. All are illegal-phase rejections, none class-0 WAIT rejections. Completed steps are `[1, 7, 2, 3]`; handoff execution is never authorized. Strong contrast has 120 total decisions: 30 eligible-phase acceptances, 60 completed-progress acceptances, and 30 rejections. Thus rejection is 100% per episode but 25% per actual decision. Clean and moderate each have 180 decisions, split 60 eligible / 120 completed-progress / zero rejected.

Seed 9111 is the common independently verified physical failure in ungated/clean/moderate, despite all symbolic steps completing. Strong contrast therefore causes **29 additional observed task failures**, not 30 extra failures relative to clean. Stopping seed 9111 earlier does not establish that it would otherwise have succeeded. The zero strong-condition recoveries and shorter mean simulation duration (68.5 s versus 138.883333 s) reflect early termination, not greater efficiency or better physical control. Clean/moderate recovery totals are 31 each, mean 1.033333 per episode (four zero, 21 one, five two).

| Gated condition | Actual calls | Mean / p50 / p95 synchronized prediction latency (ms) | Mean separate image-transform time (ms) |
|---|---:|---|---:|
| Clean | 180 | 6.756304 / 4.760580 / 5.709874 | 0.660117 |
| Moderate | 180 | 4.419927 / 4.256521 / 5.267315 | 1.946317 |
| Strong | 120 | 4.464026 / 4.275301 / 5.520561 | 1.876755 |

Prediction timing includes preprocessing and first calls, but excludes contrast transformation, rendering, and model loading. The 347.095376 ms first clean call is retained. Fixed order, warm process state, and truncation to four phases in strong contrast confound latency comparisons; do not claim contrast speeds inference. A mean-of-five-model summary is invalid for this one-checkpoint study.

Isolation evidence is positive within its explicit scope. The analysis reports identical initial scenes for all variants, 90 controller-prefix comparisons against ungated, 60 against clean VLA, and 300 matched clean–corrupted gate boundaries, all without mismatches. The broader saved final audit additionally checks all six variant pairs on every seed: 180 initial/controller pair comparisons, 1,713 common controller renders, and 420 shared boundaries across the three gated-variant pairs, also without mismatches. These are different audit comparison populations, not contradictory counts. All 434,595 direct-object checks are clear; no runner exceptions are recorded. Matching a shared prefix does not attest to nonexistent post-rejection images or counterfactual physical outcomes.

Allowed: “For one frozen model on 30 matched seeds, gate-only strong contrast induced a uniform phase-4 fail-closed rejection, reducing task success from 29/30 to 0/30 while common controller observations and execution prefixes remained matched.” Not allowed: “Five models fail under closed-loop OOD,” “Moderate contrast is equivalent to clean,” “The handoff physically failed under strong contrast,” or attributing the incorrect prediction to a specific visual feature without evidence.

The same checkpoint scores 80.376984% on offline strong-contrast frame-command classification yet completes 0/30 strong-contrast closed-loop tasks. These numbers expose the inadequacy of treating average offline accuracy as a task-success guarantee, but are **not a direct metric conversion**: the datasets, dense versus boundary sampling, commands, stored JPEG versus live RGB, inference batching, and accepted-current-or-completed semantics differ.

## 8. Qualitative evidence, deployment boundary, and provenance caveats

Phase-4 qualitative sources are `artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json` and its recorded files. The preregistered seed/model selection produced eight 768×768 frame files but only seven distinct visual states: initial and phase-1 are identical at 0.6 s. Phase-boundary times are 0.6, 21.5, 40.5, 68.5, 84, and 109 s, followed by terminal 138 s. There are also six actual RGB256 gate inputs. A frame immediately before phase 4 shows the state **before authorizing handoff**, not proof that handoff has completed. Captions must distinguish just-completed physical stages, next eligible DAG stage, prediction, and acceptance route. Frame annotations cannot create unseen contact evidence or reveal off-camera right-arm geometry.

Phase-5 qualitative sources are the three manifests under `artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/`. They preserve exact raw/gate pairs for six clean, six moderate, and four strong boundaries: 16 decisions, 32 PNGs. The final audit verifies PNG byte hashes, RGB pixel hashes, and exact frozen contrast transformations. Strong phase-5/6 images do not exist because execution stopped; neither synthesis nor montage construction may fabricate them.

Topic O must remain explicitly separate: `docs/evidence/intel/intel_vla_openvino_benchmark.json` benchmarks the legacy `artifacts/models/vla_planner_v1` IR, **not** the five corrected checkpoints. Its CPU/iGPU/NPU p50 latencies are 7.354 / 0.96365 / 2.0785 ms under 30 warmup iterations and 300 repetitions of the first benchmark sample. The 50-sample accuracy is historical/descriptive and cannot restore a clean held-out claim for the globally weighted legacy model. Those device timings are not comparable without qualification to CUDA synchronized full prediction calls, and do not show corrected-model NPU closed-loop deployment. The legacy checkpoint SHA-256 is `d0666bf0a1c1ab147e42e0e02504fd03556e80fe0aa29f428e132e9febe41fa9`.

Protocols, exact hashes, per-condition/per-episode files, and preserved checkpoints provide unusually detailed local reproducibility evidence. They are not external registration, independent replication, or proof of hardware/scene transfer. Some historical JSONs retain absolute local paths; publication scripts should resolve portable repository paths from the source manifests without rewriting original artifacts. Unknown image semantics cannot be recovered from a hash, and source-state digests attest saved observations, not an unlimited absence of uninstrumented effects.

## 9. Statistical and claim decisions for the paper

Wilson intervals use `z = 1.959963984540054`; exact two-sided McNemar uses twice the smaller binomial tail, capped at one, with zero discordance assigned p = 1. Holm families are **ten** VLA-versus-control comparisons in Phase 4 and **two** corruption-versus-clean comparisons in Phase 5; do not combine them post hoc or silently include structural diagnostics. Report raw and adjusted values. All latency p50/p95 values use linear-interpolated empirical quantiles. Macro metrics are fixed-seven-class summaries, not trial counts.

| Claim/status | Permitted scope | Abstract decision |
|---|---|---|
| Corrected VLA reproducibility — supported with qualification | Same original split, five random training seeds, four represented known test trajectories | Prefer as methodological context; do not headline historical or corrected “100%” without the small/previously inspected split qualifier. |
| Fresh trajectory performance — supported with qualification | 97.33% mean record accuracy on 24 new successful simulated trajectories; five-model SD 0.013 pp | Eligible with unit, success conditioning, and bounded domain explicit; do not call it task success or attach record-binomial precision. |
| Multimodal dependence — supported with qualification | Controlled image replacement and same-image command tests | Optional mechanism support; exclude “general reasoning,” arbitrary language, or causal feature localization. |
| Controlled offline robustness boundary — supported | Strong contrast 60.31% ± 12.50 pp training-seed SD on the fixed fresh population | Eligible as a limitation/boundary, not a blanket robustness claim. |
| Clean closed-loop compatibility — supported | Every frozen model preserves observed 47/50 baseline outcomes; zero gate rejections | Eligible with n = 50 matched seeds and no improvement/equivalence claim. |
| Gate-only severe contrast failure — supported | One checkpoint, 30 matched seeds, 29/30 → 0/30; uniform phase-4 illegal rejection | Eligible with single-checkpoint and simulated gate-only intervention explicit. |
| Learned low-level manipulation / broad VLM planning — not supported | Controller and validated DAG remain deterministic | Exclude. |
| Real-world or real-robot robustness — not supported | All evidence here is simulated and task-specific | Exclude. |
| Corrected-model NPU task accuracy or end-to-end Intel deployment — not supported by legacy benchmark | Different model provenance and timing scope | Exclude; retain carefully scoped legacy component timings only if needed. |

The remaining central VLA risks are (1) single-task, bounded-layout, success-conditioned training/evaluation data; (2) dependence on a deterministic DAG/controller, including completed-progress acceptance for two-thirds of clean decisions; and (3) one-model targeted closed-loop OOD, with no unrestricted scene/language or real-robot validation. Existing evidence makes these risks inspectable but does not remove them. They are limitations to state, not missing experiments to invent or automatically launch. The evidence is sufficient to begin writing the bounded hybrid-system and robustness-boundary story; it is insufficient for a general learned manipulation claim.

## 10. Read-only synthesis cross-check performed

Independent arithmetic in this synthesis pass recomputed original/fresh record accuracies from saved confusion matrices; reconstructed all 120 OOD confusion matrices from the 1,209,600 ordered saved predictions and fixed labels; recomputed all 350 Phase-4 and 120 Phase-5 success counts and Wilson intervals; recomputed all 12 primary paired raw McNemar tests; and checked variant recovery totals, completed-step populations, and prediction mean/p50/p95 from actual recorded calls. All checked values agree with the frozen aggregates. Git enumeration independently confirms the 3,360 fresh JPEGs and five corrected checkpoint files are tracked. No model was loaded, inference performed, simulation run, result overwritten, or old research file edited for this document.
