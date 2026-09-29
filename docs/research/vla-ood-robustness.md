# Phase 3B: controlled language and camera robustness

## FACT: reconstruction and preregistration

This phase started by inspecting the private research repository, its Git history, protocols, notes, and saved artifacts. Local HEAD and live `research/main` both matched **`7e57d3b9f3cc9ffaad06d42a53f9806cf390ea95`**. All five checkpoint hashes, fresh records and metadata hashes, and all **3,360 JPEG hashes** matched the frozen Phase 3A audit. The baseline contains **24 represented source trajectories**, **3,360 images**, and **10,080 image/command records**. Of the original 25 planned source trajectories, seed 8024 failed independent full-task verification and remains excluded from VLA examples. No source collection, training, or clean model evaluation was repeated.

The OOD protocol and 21 fixed paraphrase templates were committed and pushed in **`c6a5b78` before any OOD inference**. The evaluator was committed and pushed in `c31fbb9`; aggregation code was committed in `5cfc4e4`. Protocol, templates, perturbation parameters, performance thresholds, and failure-selection rules were unchanged after viewing predictions. The original holdout and model files were read only. All canonical-language/clean-image metrics are reused from the saved Phase 3A aggregate.

The study comprises **24 new conditions × five frozen checkpoints = 120 evaluations**, plus the reused clean baseline. Each evaluation uses the same 10,080 records and 24 trajectory units. Model-seed sample SD summarizes five fitted models; trajectory ranges and threshold counts summarize 24 source trajectories. The study does not treat these repeated model/condition measurements, adjacent frames, or three commands per image as independent trajectories, and performs no frame-based significance tests.

## FACT: frozen perturbations and implementation checks

The three paraphrase sets each contain a broad table-setting command and six skill templates. Matching rows select the template for their source phase; blocked rows select the template for their **requested** phase while retaining ground-truth WAIT (0). The `artifacts/research/vla_ood_input_audit.json` audit reports zero exact-string overlap against every original split and fresh canonical commands, no truncation beyond 24 tokens, and no token-sequence or token-multiset collisions with canonical commands or between the new templates. Set 1 uses familiar vocabulary in new combinations; sets 2 and 3 introduce natural new words. All templates preserve the intended objects, arms, destinations, and phase-1 concurrency, and were reviewed before inference.

The frozen tokenizer maps unfamiliar words to one UNK token and the text encoder mean-pools word embeddings, discarding order. Unknown-token counts are recorded for every template; possessive “table's” also produces an unknown `s` token. These model properties are relevant to interpreting language errors, but do not by themselves identify the cause of each failure. No vocabulary or model weights were changed.

| Camera family | Mild | Moderate | Strong |
| --- | ---: | ---: | ---: |
| Brightness multiplier (dimming) | 0.85 | 0.65 | 0.45 |
| Contrast multiplier | 0.80 | 0.50 | 0.25 |
| Gaussian blur radius, native pixels | 0.5 | 1.5 | 3.0 |
| Gaussian noise SD, 8-bit levels | 5 | 15 | 30 |
| JPEG quality | 70 | 40 | 15 |
| One gray-square occlusion, image-area fraction | 1% | 2.5% | 5% |

Perturbations operate on decoded 256×256 RGB images before the unchanged bilinear resize to 128×128 and ImageNet normalization. Noise fields and occlusion centers are deterministic from the image path, family, and fixed seed 912026, and are shared across severities. The combined conditions pair each brightness severity with paraphrase set 2, giving matched language-only and brightness-only comparisons. No simulator state enters a transform. Occlusion preserves the latent task label but can hide evidence needed to identify it.

Pre-outcome tests checked blocked-command semantics, paraphrase novelty and truncation, deterministic transforms, unchanged source pixels, and exact clean preprocessing equivalence. Independent CPU checks verified image/command/label ordering across multiple batches. Inference uses the same batch size 128 and CUDA bfloat16 precision as the saved baseline. Each condition artifact preserves all five ordered prediction arrays, frame and trajectory metrics, hashes of transformed image caches and commands, checkpoint hashes, implementation hashes, timestamps, environment details, and runtimes. Complete condition files cannot be overwritten.

## FACT: complete robustness results

Accuracy and trajectory ranges below are percentages; SD and clean-minus-condition drop are percentage points. The range is over **24 trajectories after averaging each trajectory across the five models**. The final column counts those trajectory means strictly below 90%. Negative drops are small observed improvements, retained as measured. The aggregate also preserves each model's separate threshold counts at 95%, 90%, and 80%, macro recall/F1, per-class precision/recall/F1, and confusion matrices.

| Condition | Accuracy mean ± model SD | Clean drop | Trajectory range | Below 90% / 24 |
| --- | ---: | ---: | ---: | ---: |
| Clean, reused | 97.333 ± 0.013 | 0.000 | 96.860–97.749 | 0 |
| Language 1 | 97.071 ± 0.598 | 0.262 | 96.570–97.662 | 0 |
| Language 2 | 91.329 ± 3.729 | 6.004 | 90.483–92.511 | 0 |
| Language 3 | 87.855 ± 4.733 | 9.478 | 86.860–88.918 | 24 |
| Brightness mild | 97.339 ± 0.040 | −0.006 | 96.860–97.706 | 0 |
| Brightness moderate | 97.365 ± 0.065 | −0.032 | 96.860–97.729 | 0 |
| Brightness strong | 85.611 ± 5.235 | 11.722 | 80.193–87.101 | 24 |
| Contrast mild | 97.369 ± 0.043 | −0.036 | 96.860–97.706 | 0 |
| Contrast moderate | 97.575 ± 0.249 | −0.242 | 97.246–97.923 | 0 |
| Contrast strong | 60.306 ± 12.502 | 37.028 | 58.312–62.029 | 24 |
| Blur mild | 97.333 ± 0.019 | 0.000 | 96.860–97.749 | 0 |
| Blur moderate | 97.524 ± 0.116 | −0.190 | 97.053–97.835 | 0 |
| Blur strong | 80.067 ± 8.590 | 17.266 | 77.403–81.304 | 24 |
| Noise mild | 97.337 ± 0.022 | −0.004 | 96.860–97.749 | 0 |
| Noise moderate | 97.337 ± 0.046 | −0.004 | 96.860–97.662 | 0 |
| Noise strong | 97.369 ± 0.154 | −0.036 | 96.860–97.826 | 0 |
| JPEG mild | 97.329 ± 0.018 | 0.004 | 96.860–97.706 | 0 |
| JPEG moderate | 97.325 ± 0.026 | 0.008 | 96.860–97.662 | 0 |
| JPEG strong | 97.343 ± 0.018 | −0.010 | 96.860–97.835 | 0 |
| Occlusion mild | 97.337 ± 0.009 | −0.004 | 96.812–97.749 | 0 |
| Occlusion moderate | 97.202 ± 0.047 | 0.131 | 96.135–97.874 | 0 |
| Occlusion strong | 96.506 ± 0.520 | 0.827 | 95.604–97.273 | 0 |
| Combined mild | 91.343 ± 3.693 | 5.990 | 90.580–92.424 | 0 |
| Combined moderate | 91.562 ± 3.491 | 5.772 | 90.773–92.367 | 0 |
| Combined strong | 78.992 ± 6.695 | 18.341 | 74.879–80.531 | 24 |

New model inference, including checkpoint loading in each measured evaluation, totaled **284.23 s**; image-cache construction totaled **337.26 s**. Their sum is **621.49 s (10.36 min)** and excludes input-hash validation, some report construction, and Git operations. These are offline evaluation timings, not robot-control latency. Every new condition metric was recomputed from its ordered predictions during aggregation; all source hashes remained valid. Matched brightness/combined conditions had identical transformed-image hashes, and all language-only conditions used identical clean-image hashes.

## FACT: failure taxonomy and trajectory behavior

1. **Wording-sensitive command gating.** Language sets 2 and 3 reduce accuracy by 6.004 and 9.478 points. Their mean WAIT recall falls to **85.155% and 84.446%**, compared with support-weighted execution recall **94.417% and 89.560%**. Thus incompatible requests receive non-WAIT predictions, while some matching requests receive WAIT predictions. In language set 3, broad-command accuracy is **96.399%**, but matching-skill accuracy is **82.720%**. Models 123 and 3407 predict WAIT for all 504 matching phase-1 requests; models 42 and 7777 predict WAIT for all 672 matching retrieval requests. These are observed wording-sensitive failures; attributing them solely to unknown tokens would exceed the evidence.

2. **Visual phase confusion and false WAIT.** Strong contrast is the worst tested family: mean macro recall **53.225%** and macro F1 **46.338%**, with overall accuracy ranging **48.641–80.377% across model seeds**. Mean recalls for retrieval (3), handoff (4), and spoon-right (5) fall to **8.899%, 21.510%, and 18.086%**. WAIT remains comparatively robust at **91.595%**, versus execution recall **44.661%**. Strong blur especially harms spoon-right recall (**30.818%**); strong dimming harms retrieval (**54.077%**). Using the frozen 10-point class-recall-drop rule, the first crossings occur at strong severity for brightness classes 3/5/6, contrast 1/3/4/5/6, and blur 3/4/5/6. Noise, JPEG, and occlusion never cross that rule at the tested levels.

3. **Combined sensitivity.** Mild/moderate combined losses are largely language-driven: brightness alone stays near clean, and the combined result stays close to language set 2. Strong combined shift loses **18.341 points**, versus **6.004** for language alone and **11.722** for dimming alone. The combined loss exceeds their sum by **0.615 points**, a descriptive residual without a causal or statistical interaction claim. Combined mild already crosses the 10-point recall-drop rule for WAIT and handoff; strong additionally crosses it for phases 1/3/5/6.

4. **Both shared and model-specific errors.** Language set 3 has **256** records wrong for all five models and **3,586** wrong for at least one; strong contrast has **1,326/6,737**, and strong combined has **176/5,870** (shared/union errors). Their mean pairwise error Jaccards are **0.228, 0.504, and 0.211**, respectively. A retained common example under language set 3 is `test-8001/frame-00210/full_task`, true phase 2 predicted phase 1. The first five qualifying example IDs per class are saved under the frozen selection rule. Clean per-example predictions were not saved in Phase 3A, so these cannot be described as individually *newly induced* errors.

Fragile trajectories depend on the shift. Strong contrast's lowest five-model trajectory accuracy is **58.312%**, tied for seeds **8007, 8009, 8011**. Strong brightness and combined shift are worst on **8002** at **80.193% and 74.879%**; strong blur is worst on **8011** at **77.403%**. Language set 3 is worst on **8006** at **86.860%**. The losses are widespread: all 24 trajectory means fall below 90% for language 3, strong brightness, strong contrast, strong blur, and strong combined shift. Averaging models can conceal fragile models: under language set 2, no trajectory's five-model mean is below 90%, but individual seeds 42/123/3407/2026/7777 have **15/24, 24/24, 23/24, 0/24, and 0/24** below that threshold, respectively.

## RISK

The strongest observed limitation is severe contrast loss, with a **37.028-point** mean accuracy drop and substantial variation across models that had almost identical clean accuracy. New wording also exposes both false rejection and false acceptance. The gate is therefore not uniformly robust even within these bounded, label-preserving perturbations. High scores for the tested noise, JPEG, and occlusion levels apply to the specified native-resolution transformations and preprocessing, and do not imply arbitrary camera or real-world robustness.

## PROPOSED — no closed-loop execution

The evidence is sufficient to justify **freezing a bounded matched closed-loop protocol**, with these weaknesses treated as explicit evaluation conditions. It does not establish successful or safe closed-loop behavior. Before execution, the protocol should fix fresh matched scene seeds, all five checkpoints, a deterministic-controller comparator, recovery and episode budgets, independent physical success, rejection/false-execution outcomes, and complete decision traces.

The existing integration supplies concrete choices to freeze: it gates at new-step preparation; accepts either the expected phase **or the most recently completed phase** before the deterministic graph chooses the next skill; and treats WAIT or other mismatches as immediate failure. Recovery is not continuously gated. Both acceptance routes must be reported, and any change to WAIT/retry semantics must be specified before outcomes. The model currently receives only RGB and command, but the callback also has graph access; keep expected-phase and evaluator information outside model inputs. Fix raw rendered RGB versus JPEG observations, batch-1 inference, corruption placement, and synchronized latency measurement. **No closed-loop protocol or execution was started in Phase 3B.**

## Artifacts and interpretation scope

The protocol is `eval/research/vla_ood_protocol.yaml`; templates are `eval/research/vla_ood_paraphrases.json`. Complete predictions are in `artifacts/research/vla_ood_per_condition/<condition>.json`. The aggregate `artifacts/research/vla_ood_five_seed.json` preserves all per-seed/per-class/per-trajectory metrics and machine-readable arrays for language comparisons, visual severity curves, combined shifts, trajectory heatmaps, and class degradation. The companion `artifacts/research/vla_ood_failure_examples.json` retains preregistered example selections and IDs for later qualitative figures. No publication figures were produced.

This study measures bounded robustness of the task-specific gate under the listed transformations. It does not establish arbitrary visual or language generalization, real-world robustness, or general robotic intelligence. Source success-conditioning, shared deterministic controller behavior, and within-trajectory dependence remain limitations. Phase 3A's note incorrectly says the fresh JPEGs are ignored: **all 3,360 fresh JPEGs are tracked and available in the research repository**. The much larger raw source archives remain local; this phase's inference uses the tracked JPEGs.
