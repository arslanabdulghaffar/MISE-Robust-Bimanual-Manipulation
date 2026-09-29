# Phase 5: targeted closed-loop contrast validation

## FACT: scope and frozen inputs

This phase asks whether the previously observed offline contrast weakness produces gate rejection or reduced independently verified task success in closed-loop execution. It is a targeted confirmation study using one prespecified checkpoint. The learned component remains task-specific RGB-and-language progress/skill authorization; the task graph, physical manipulation, verification, and recovery remain deterministic.

The starting milestone is `8e8de5e3dd9e10ff92e79e3c0436579d26e9f2ea`, completing Phase 4. The [Phase 5 protocol](../../eval/research/vla_closed_loop_contrast_protocol.yaml) freezes the design, inherited source hashes, image isolation, endpoints, and analysis. Execution requires the protocol, runner, support, seed audit, and successful sanity record to be committed and pushed beforehand. Phase 4 is not repeated, and its controller, recovery, thresholds, timeouts, and gate semantics are unchanged.

Checkpoint training seed **2026** was specified by the user before this study, with SHA-256 `6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98`. Its saved Phase 3B offline accuracy was **97.3412698% under moderate contrast** and **80.3769841% under strong contrast**. The previously reported strong-contrast **60.306%** was the mean across five checkpoints, not this model's score. No retraining, calibration, model selection, or perturbation retuning is permitted.

## FACT: matched population and contrast

Exactly **30 environment seeds, 9101–9130**, are assigned to four variants, giving **120 planned episodes**. The [freshness audit](../../artifacts/research/vla_closed_loop_contrast_seed_audit.json) found no prior use in the retained repository history and audited preexisting local experiment records. This evidence cannot exclude undocumented external experiments. No seed replacement or exclusion is allowed. Variants run sequentially in the listed order within each seed.

| Variant | Authorization | Gate image |
| --- | --- | --- |
| Ungated | No callback | None; normal controller cameras |
| VLA clean | Frozen model 2026 | Pixel-identical independent RGB copy |
| VLA moderate | Frozen model 2026 | Contrast factor 0.5 |
| VLA strong | Frozen model 2026 | Contrast factor 0.25 |

The exact definitions come from the [frozen Phase 3B protocol](../../eval/research/vla_ood_protocol.yaml) and its unchanged [`transform_image`](../../scripts/vla_ood_common.py) function. Clean uses `visual_family=null, visual_value=null`; the other conditions use Pillow `ImageEnhance.Contrast(...).enhance(factor)`. The research wrapper calls that original function on a separate native **256×256 RGB** copy. Contrast is deterministic; observation identity does not change its pixels. There is no additional JPEG roundtrip or transform.

The unchanged planner subsequently resizes to 128×128 using bilinear interpolation, applies ImageNet normalization and the fixed tokenizer, and performs batch-1 CUDA bfloat16 inference. Every command is **“Set the table.”** The nominal scene distribution, adaptive recovery without persistent memory, 30 Hz control, 500 Hz physics, and 7,500-control-step budget are inherited unchanged.

## FACT: gate semantics and isolation

A prediction authorizes the current graph step if it equals the eligible phase or the latest completed execution phase. The latter is the maximum completed ID in 1–6; parallel mug step 7 is excluded. The deterministic graph supplies the legal successor. Class 0 WAIT and every other illegal prediction immediately fail closed. Confidence is logged without a threshold. There is no retry-until-change, remapping, additional waiting, or extra inference during recovery segments.

Only the separate array supplied to the learned gate is transformed. Controller localization, visual verification, recovery perception, and independent physical evaluation retain their normal pipeline. The runner checks unchanged raw pixels after transformation and inference and verifies that raw and transformed arrays do not share memory. The model receives neither expected/completed phases nor privileged simulator state.

A transparent controller-render wrapper hashes each original camera array and returns that same array unchanged. Gate observations use the saved original renderer, bypassing the controller trace. Matched checks compare initial randomization/state hashes, common controller-image trace prefixes, and raw gate images plus execution-prefix hashes at shared boundaries. A rejection legitimately shortens the trace; comparisons do not invent later observations. Mismatches are retained and reported.

The inherited direct-write audit compares the 28 free-object `qpos` values for plate, fork, spoon, and mug immediately before and after controller advancement, before physics. It detects net changes, not write-and-restore operations, and does not audit the drawer joint. Privileged state remains restricted to independent evaluation, read-only integrity checks, and offline analysis.

## FACT: endpoints and analysis

Primary success requires controller completion, independent physical success, no controller failure, no direct object write, and no runner exception. Failure attribution separates gate rejection from physical/controller failure and infrastructure/integrity exceptions. Each decision retains expected/predicted/latest-completed phases, acceptance reason, confidence, command, timing, and image hashes. Rejection summaries distinguish class 0 from other illegal phases; episode records retain completed steps, recoveries, and physical failure reasons.

Each variant reports successes/30 and a Wilson 95% interval. The two primary matched comparisons are moderate versus clean VLA and strong versus clean VLA, recording both succeed, clean only, corrupted only, and both fail. Effect size is corrupted-minus-clean success in percentage points. Exact two-sided McNemar p-values and Holm adjustment across these two tests are prespecified; zero discordance gives p = 1. Ungated-versus-clean is a separate descriptive diagnostic. Nonsignificance does not establish equivalence or noninferiority.

The independent unit is the environment seed. Repeated conditions, decision images, and authorization calls are not pooled as independent trials; this phase estimates no across-model variation. CUDA-synchronized prediction latency includes runtime preprocessing but excludes camera rendering and the separately measured contrast transform. All actual calls, including the first, are retained without artificial warmup; p50/p95 use linear interpolation.

## FACT: pre-study sanity and visual evidence

The [non-study sanity record](../../artifacts/research/vla_closed_loop_contrast_sanity_99993.json), seed **99993**, passed all required implementation checks. Ungated, clean, and moderate completed; strong rejected before handoff at expected phase **4**, predicting **2** with latest completed phase **3**. This retained sanity outcome triggered no tuning and contributes no study trial. Controller traces had **13/13/13/6** reads respectively, with matching common prefixes, initial states, and raw gate boundaries; there were no direct object writes or runner exceptions.

Visual evidence is preregistered for **seed 9101** in all three gated variants. Every reached authorization boundary, including rejection, saves exact raw and gate-input RGB256 PNGs with decision metadata and hashes. The fixed directory is `artifacts/research/vla_closed_loop_contrast_visualization/seed_9101`. Failed sequences are retained without substitutes or fabricated future phases. Montage design is deferred.

This study concerns one checkpoint and a bounded simulation task. Offline JPEG record accuracy and raw-RGB boundary authorization are different populations and endpoints. After all 120 episodes and analysis, the protocol requires a committed, pushed milestone and a stop; another VLA experiment is not automatically authorized.

## FACT: completed study and integrity

The protocol, runner, support, analyzer, tests, seed audit, sanity record, and initial methods note were committed and pushed as **`9a077acdbdb0e1d3cf416b651c193d55bba7f1a3` before seed 9101 ran**. All **120/120 planned episodes** completed once, sequentially, with no exclusions, replacements, retuning, or reruns. Collection ran on 2026-09-29 from 15:30:50.754 to 15:53:58.528 UTC: 23.130 minutes including shared startup/bookkeeping, with **1,383.571 s (23.060 min)** summed episode wall time. The successful sanity's fingerprints match the executed study; all 49 applicable pure unit tests pass.

The [complete result](../../artifacts/research/vla_closed_loop_contrast.json) has SHA-256 `9240a7f029523c0cd5132fad6afd5bc44e186eb46b9517cfb9f8bdfc51e0a1d0`. The [structured analysis](../../artifacts/research/vla_closed_loop_contrast_analysis.json) has SHA-256 `7ccb8f4c2eaa2a4eb739c834db28efbd254f7b1fea06cb30586adf1147e3e038`; the analyzer implementation hash is `3bf4ee5da1e49eb46f16a4360d6c656d8a089eb6e59f0872f43cf7e8fc907e07`. The result lists the path and checksum of each immutable episode file under `artifacts/research/vla_closed_loop_contrast_episodes/`. The analysis verifies the 120 episode wrappers against the aggregate, all 21 inherited source hashes, checkpoint 2026, protocol, and saved visual evidence.

All four initial randomized scenes matched within every seed. All **90 controller-image prefix comparisons against ungated**, **60 contrast-versus-clean controller-image prefix comparisons**, and **300 shared gate-boundary comparisons** passed. Shared gate boundaries matched in raw RGB, controller trace prefix, action/physics prefix hashes, simulation time, and control-step index. Every logged source image remained unchanged after transformation and inference, and every gate array had separate storage. Strong rejection truncates execution; these checks compare observed common prefixes, not unexecuted suffixes.

The direct-object-write audit recorded **434,595 checks and zero violations**, with no runner exceptions or mixed/other failures. These results support the intended isolation: the contrast intervention changed only what the learned gate saw, not controller localization, verification, recovery perception, or independent physical scoring. No production source or prior research artifact was changed.

The separate [independent final audit](../../artifacts/research/vla_closed_loop_contrast_final_audit.json), SHA-256 `e25272feabe94b5c372be71bd0deb2cce9c15221d59dbd585d963f412d62708b`, found no issues. It additionally checked all six variant pairs per seed: 180 initial-scene/controller-prefix pairs, 1,713 common controller renders, and 420 common gate boundaries across all three gated-variant pairs. All **4,040 files tracked at the starting milestone** were byte-identical to their original Git blobs; all 32 saved PNGs passed independent pixel/contrast verification. These broader pair counts include comparisons beyond the prespecified clean-reference analysis above.

## FACT: primary and paired results

| Variant | Full-task success | Success rate | Wilson 95% interval | Gate-rejection episodes | Physical/controller failures |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ungated clean baseline | 29/30 | 96.667% | 83.330–99.409% | 0/30 | 1/30 |
| VLA-2026 clean | 29/30 | 96.667% | 83.330–99.409% | 0/30 | 1/30 |
| VLA-2026 moderate, factor 0.5 | 29/30 | 96.667% | 83.330–99.409% | 0/30 | 1/30 |
| VLA-2026 strong, factor 0.25 | 0/30 | 0.000% | 0.000–11.351% | 30/30 | 0/30 before gate stop |

Each contrast condition is paired with clean VLA on the same 30 seeds. Differences below are **contrast minus clean**, not relative percent changes.

| Comparison | Both succeed | Clean only | Corrupted only | Both fail | Difference, pp | Exact two-sided McNemar p | Holm-adjusted p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Moderate vs clean | 29 | 0 | 0 | 1 | 0.000 | 1.000 | 1.000 |
| Strong vs clean | 0 | 29 | 0 | 1 | −96.667 | 3.7252903 × 10⁻⁹ | 7.4505806 × 10⁻⁹ |

The separate ungated-versus-clean diagnostic is 29 both succeed, zero discordant pairs, and one both fail, with difference 0 pp and exact p = 1. Their full physical action/state hashes, completed steps, recoveries, simulation times, and physical failure reasons matched on all 30 seeds. Moderate contrast had the same per-seed outcomes as clean. Neither zero discordance nor p = 1 establishes equivalence or noninferiority.

The complete seed × condition matrix and plot-ready arrays are retained in the analysis. Its outcome patterns are exactly:

| Environment seeds | Count | Ungated | Clean VLA | Moderate | Strong |
| --- | ---: | --- | --- | --- | --- |
| 9101–9130 except 9111 | 29 | Success | Success | Success | Gate rejection |
| 9111 | 1 | Physical verification failure | Physical verification failure | Physical verification failure | Gate rejection |

## FACT: rejection mechanism, physical failure, and recovery

All **30 strong-contrast episodes** failed closed at the **start of phase 4, A→B spoon handoff**, at simulation time **68.500 s**. Each predicted **phase 2** while the eligible phase was **4** and latest completed execution phase was **3**. The prediction matched neither legal authorization route. The exact controller reason was `VLA progress gate predicted phase 2; eligible phase is 4, latest completed visual phase is 3.` All 30 were **illegal-phase rejections**, with **zero class-0 WAIT rejections**. There were no gate rejections under clean or moderate contrast.

| Gate condition | Actual decisions | Eligible-phase acceptance | Completed-phase-progress acceptance | Rejected | Predicted phase sequence, every seed |
| --- | ---: | ---: | ---: | ---: | --- |
| Clean | 180 | 60 (33.333%) | 120 (66.667%) | 0 | 1, 1, 2, 3, 5, 5 |
| Moderate | 180 | 60 (33.333%) | 120 (66.667%) | 0 | 1, 1, 2, 3, 5, 5 |
| Strong | 120 | 30 (25.000%) | 60 (50.000%) | 30 (25.000%) | 1, 1, 2, 2; then stop |

The **25% decision rejection fraction** under strong contrast must not be confused with its **100% episode rejection rate**. Each strong episode completed four symbolic steps, IDs `[1, 7, 2, 3]`, then stopped before handoff execution. No later spoon-placement or fork-placement gate decision exists for this condition. Every ungated, clean, and moderate episode completed all seven symbolic steps, IDs `[1, 7, 2, 3, 4, 5, 6]`.

Seed **9111** failed independent physical-handoff certification in the ungated, clean, and moderate conditions despite controller completion, all four objects passing final placement checks, and an open drawer. The final evaluator recorded `handoff_complete=false`, `handoff_phase="awaiting_A"`, no forbidden collisions, and no other violations. Its reason was `Independent evaluation failed: physical_handoff`. This is a physical/controller failure detected at final scoring, not a VLA rejection. Under strong contrast, seed 9111 instead stopped earlier at the gate; absence of a recorded physical failure there does **not** show that the later physical execution would succeed.

Ungated, clean, and moderate each recorded **31 recovery attempts**, mean **1.033/episode** (sample SD across 30 environments 0.556): four episodes used zero, 21 used one, and five used two attempts. Strong had **zero recoveries** because all runs stopped before those later recovery opportunities; that is truncation, not improved recovery efficiency. Mean simulation time was **138.883 s** for each of the first three conditions and **68.500 s** for strong.

## FACT: timing and exact visual evidence

| Variant | Prediction calls | Prediction mean / p50 / p95, ms | Image-preparation mean, ms | Mean episode wall, s |
| --- | ---: | ---: | ---: | ---: |
| Ungated | 0 | — | — | 11.580 |
| Clean VLA | 180 | 6.756 / 4.761 / 5.710 | 0.660 | 13.659 |
| Moderate | 180 | 4.420 / 4.257 / 5.267 | 1.946 | 13.704 |
| Strong | 120 | 4.464 / 4.275 / 5.521 | 1.877 | 7.176 |

The clean condition's first actual prediction, seed 9101 phase 1, took **347.095 ms** and remains included as preregistered. All variants use the same checkpoint; fixed ordering, first-call overhead, and different reached-boundary populations limit comparisons of their mean inference times. Prediction timing excludes contrast/image preparation, rendering, model loading, and JSON persistence. Image-preparation timing includes the native copy/conversion and frozen transform (clean is a pixel-identity path). Episode wall time includes environment creation, execution, rendering, inference, audit bookkeeping, and saved PNG encoding for seed 9101, but excludes shared model/scene loading, environment teardown, and episode JSON persistence. Shorter strong-condition runtime reflects earlier failure, not faster completion.

Seed **9101** retains six raw/gate frame pairs for clean, six for moderate, and four for strong: **32 RGB256 PNGs at 16 reached decisions**, plus three manifests. All file and pixel hashes passed. The original Phase-3B function reproduced every saved gate image exactly from its saved raw image; common raw images were pixel-identical across conditions. No future strong-contrast frames or replacement seed were generated.

| Condition | Manifest with every reached boundary | Exact phase-4 gate input |
| --- | --- | --- |
| Clean | [clean manifest](../../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_clean/manifest.json) | [clean handoff-boundary RGB](../../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_clean/decision_03_phase_4_gate.png) |
| Moderate | [moderate manifest](../../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_moderate/manifest.json) | [factor-0.5 handoff-boundary RGB](../../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_moderate/decision_03_phase_4_gate.png) |
| Strong | [strong manifest](../../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_strong/manifest.json) | [factor-0.25 rejected gate RGB](../../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/vla_strong/decision_03_phase_4_gate.png) |

These are exact native model observations, useful for a later contrast-evidence figure. They do not certify contact or establish which particular visual feature caused the prediction change. No montage was designed.

## INFERENCE

The learned progress/skill gate is compatible with clean closed-loop execution but exhibits a **measurable system-level robustness boundary under the inherited strong contrast degradation**. For the prespecified checkpoint, factor 0.25 changed every handoff-boundary prediction from an accepted completed-phase 3 under clean/moderate to illegal phase 2, producing 30 gate stops and **29 additional task failures relative to clean**. The thirtieth matched seed failed for a different reason under clean, so a 30/30 gate-rejection count is not a 30/30 additional-success-loss count. Matched raw observations, execution prefixes, and controller-image traces support gate-input isolation of the intervention.

Moderate factor 0.5 showed **no observed degradation** in this bounded sample: it retained clean's predictions, 29/30 task successes, and zero gate rejections. This is evidence of bounded robustness at the frozen moderate level, not proof of equivalence or a guarantee across other shifts.

The existing offline weakness therefore **does translate to closed-loop degradation here**. However, the model's saved strong-contrast offline record accuracy of 80.377% cannot be numerically converted to task reliability: its closed-loop success was 0/30 because a repeated single illegal boundary decision terminates each task. Offline records include different commands, correlated phases, JPEG observations, and successful source trajectories; this study uses raw RGB and the canonical command at reached boundaries. The result does not establish a general mapping from offline accuracy to closed-loop success, robustness of other checkpoints, or end-to-end learned robotic control.

## RISK

The sample contains 30 matched nominal environments and one prespecified checkpoint, not 90 independent learned-model trials. It does not test arbitrary OOD, other tasks, hardware, or robustness of the controller's own camera pipeline. The unchanged fail-closed rule prevents further execution on illegal authorization; this study measures the resulting loss of task completion, not a failure of that rule to stop. Strong-condition runs never expose their later physical execution. The separate physical-handoff certification weakness at seed 9111 remains unresolved by endpoint records, and visual boundary images alone cannot diagnose its dynamics.

## PROPOSED — next paper phase, not executed

Move to **paper synthesis, claim auditing, and reproducible figure preparation** using the frozen results from Phases 2–5: separate offline record accuracy from physical task success; show the learned authorization/deterministic execution boundary; assemble the saved Phase-4 workflow frames, matched outcome data, contrast success/rejection results, and exact seed-9101 gate inputs. State both clean compatibility and strong-contrast failure prominently, including the independent physical-handoff limitation. Any deeper handoff investigation or new model/robustness experiment would require a separate instruction and protocol. No additional VLA experiment was started after this 120-episode study.
