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
