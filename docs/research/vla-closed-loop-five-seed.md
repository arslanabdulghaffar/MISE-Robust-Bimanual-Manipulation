# Phase 4: fresh matched closed-loop VLA evaluation

## FACT: scope and preregistration

This phase tests whether the frozen task-specific vision-language progress/skill gate preserves full-task execution when integrated with MISE's deterministic controller. The learned component receives overhead RGB and the canonical command, **“Set the table.”** The validated task graph, camera-guided manipulation, visual verification, bounded adaptive recovery, and independent physical evaluator remain deterministic. The experiment evaluates this specific integration in the bounded table-setting domain; it does not evaluate end-to-end learned robotic control.

The verified starting milestone is `bfa24edcbfd5f406f6efe4bed8914090d2823644`, completing Phase 3B. The protocol, research runner, visualization support, seed audit, sanity artifact, and implementation tests were frozen in **`e3fdb1e99feaf3c88f15d7c005c044c08f0e8389`** before study execution. The protocol is [`eval/research/vla_closed_loop_50_protocol.yaml`](../../eval/research/vla_closed_loop_50_protocol.yaml), SHA-256 `01b2d04395c1acea511df340ad007049defb05c85e476375f261c83803345cc1`. The runner verifies the frozen prerequisites against the live private `research/main` before study execution and records protocol, runner, support, and production-source hashes with episode results. Completed artifacts are saved exclusively and cannot be overwritten by the runner.

The five checkpoints are the original Phase 2 models with training seeds **42, 123, 2026, 3407, and 7777**. Their complete hashes are frozen in the protocol and checked against the earlier Phase 2, 3A, and 3B records. There is no retraining, calibration, confidence-threshold tuning, checkpoint selection, outcome-based optimization, or modification of prior results. Scene randomization, recovery candidates, task graph, physical trajectories, verification thresholds, and timeouts retain their existing implementation. This methods record was prepared from the frozen sources and pre-study sanity evidence without consulting study-seed outcomes.

## FACT: matched population and controls

The preregistered population contains exactly **50 fresh environment seeds, 9001–9050**, each evaluated under seven variants, for **350 planned episodes**. The variants run sequentially in seed-major order: ungated, oracle structural gate, VLA-42, VLA-123, VLA-2026, VLA-3407, and VLA-7777. No study seed may be excluded or replaced. Every variant retains a denominator of 50.

The [seed audit](../../artifacts/research/vla_closed_loop_seed_audit.json) found no use of 9001–9050 in the retained history reachable from the Phase 3B base commit or the audited preexisting local research/data records, including ignored text artifacts. Its scope comprises 66 reachable commits, 257 historical candidate blobs, and 229 local files. Numeric substrings within hashes or decimal metrics were distinguished from seed identifiers. This establishes freshness within the retained evidence; undocumented external experiments cannot be excluded.

The ungated baseline uses `FullTaskController` with adaptive recovery and no `step_authorizer`. The oracle structural control inserts the same callback interface and always returns the currently eligible graph phase. It uses graph structure alone, without object state or contacts, and is not an intelligent oracle policy. Its role is to test whether inserting the authorization mechanism changes physical execution. Matched comparisons include action hashes, post-physics `qpos` hashes, initial-state hashes, randomization, outcomes, completed steps, recoveries, failures, simulation time, and control-step counts. Any mismatch is retained for reporting.

All variants use the existing nominal scene constructor: object XY jitter of ±6 mm for plate and mug and ±3 mm for spoon and fork, mass scale 0.97–1.03, and friction scale 0.95–1.05. Initialization includes the existing 300 physics settling steps. Control runs at 30 Hz with 500 Hz physics and the unchanged 7,500-control-step budget. Recovery uses the existing bounded adaptive strategy without persistent recovery memory or memory writes. No language paraphrases or camera corruptions are applied in this clean study.

## FACT: authorization and observations

Authorization is requested only when the existing controller prepares a new execution step. A prediction is accepted when it equals either the currently eligible phase (`eligible_phase`) or the latest completed execution phase (`completed_phase_progress`). In the latter case, the deterministic validated graph supplies the legal successor. “Latest completed” is the maximum completed symbolic ID restricted to phases 1–6; mug step 7 is excluded because it executes alongside the initial drawer phase.

Under the canonical valid command, class 0 WAIT/BLOCKED means no authorization and immediately terminates the episode as a gate rejection. Any prediction matching neither accepted phase also fails closed. Confidence is logged but does not affect authorization. There is no class remapping, confidence threshold, repeated inference until a prediction changes, or additional waiting behavior. Existing recovery segments do not introduce extra gate calls.

Each model receives the raw 256×256 overhead RGB observation and command only. Expected phase, completed phase, object poses, contacts, and evaluator state are not model inputs. The unchanged runtime applies bilinear resizing to 128×128, ImageNet normalization, the fixed tokenizer, batch size 1, and CUDA bfloat16 inference. This runtime observation differs from the stored quality-90 JPEG inputs and batch-128 evaluation used in the preceding offline phases. Offline record accuracy and closed-loop task success therefore measure different endpoints under their respective observation and inference procedures.

The research runner records every decision's active task step, expected and predicted phases, latest completed phase, acceptance, acceptance or rejection reason, confidence, synchronized latency, command, simulation time, and control-step index. These records are checked against the production controller's decisions. The complete research log is necessary because the existing controller's rejection path and copied event records do not contain all acceptance metadata.

## FACT: endpoints, integrity, and timing

The primary endpoint requires controller completion, independently verified full-task success, no controller failure, and no detected direct object write. Secondary records retain completed symbolic steps, physical and gate failure reasons, recovery attempts, simulation and wall times, integrity checks, decision counts, and the independent evaluator snapshot.

Failure attribution distinguishes **VLA gate rejection**, **physical/controller failure without gate rejection**, and **mixed/other** infrastructure or integrity failures. A gate rejection establishes that authorization stopped at an eligible boundary; it does not establish that the remaining physical task would otherwise have succeeded. Physical failures are not attributed to the VLA merely because a learned gate was present.

The direct-write audit copies and compares all seven free-joint `qpos` values for each of plate, fork, spoon, and mug immediately before and after every `controller.advance()`, before physics advances. This preserves the historical 28-value integrity check. Initialization randomization precedes this audit. The check detects net changes during `advance()`; it does not detect a write followed by restoration and does not include the drawer joint. Privileged state is restricted to independent scoring, read-only integrity checks, and offline analysis/visualization, with no feedback into the gate or controller.

Inference latency measures the entire `predict()` call, including preprocessing and return, with CUDA synchronization immediately before and after timing. Camera rendering and model loading are excluded. All actual decisions, including first calls, contribute; there is no artificial warmup or discarded warmup sample. Means and p50/p95 values use the recorded decision population, with NumPy's linear-interpolation percentile convention.

Episode wall time starts before environment creation and includes initialization, execution, camera rendering, inference, scoring, and research bookkeeping. It includes offline frame rendering for the single preregistered visualization episode. Checkpoint loading, shared scene construction, result-file persistence, and environment teardown are outside that episode timer. These timings are distinct from both simulation time and the preceding offline batch-evaluation runtimes.

## FACT: frozen analysis

Each variant is summarized as successes/50 with a Wilson 95% interval using `z = 1.959963984540054`. Each learned model is compared separately against the ungated and structural controls on the same 50 seeds. The matched table records both succeed, control only succeeds, VLA only succeeds, and both fail. Effect size is VLA success rate minus control success rate in percentage points. Exact two-sided McNemar p-values use twice the smaller binomial discordance tail, capped at one, with p = 1 for zero discordance. Raw p-values and Holm-adjusted p-values across the ten learned-versus-control comparisons are reported; the ungated-versus-structural diagnostic is separate. No noninferiority or equivalence margin was preregistered.

Across the five fitted models, mean and sample SD summarize success rate, gate-rejection rate, mean decisions per episode, mean/p50/p95 latency, and mean recovery attempts per episode. The environment seed remains the physical trial unit: the 250 learned-model episodes share the same 50 environments and are not treated as 250 independent environment trials. No frame- or decision-level independence test is used.

The analysis also preserves the 50-seed × seven-variant outcome matrix, the number of learned models succeeding per seed, agreement and training-seed sensitivity, physical failures across all variants, and baseline-success seeds with learned gate rejections. Decision summaries distinguish both acceptance routes from rejection and tabulate predicted-to-expected rejection confusion and failure concentration across the six execution phases.

## FACT: sanity and visualization provenance

The [sanity artifact](../../artifacts/research/vla_closed_loop_sanity_99992.json) uses non-study seed **99992** for the ungated control, structural control, frozen model 2026, and injected WAIT/illegal-phase probes. Its required checks passed before the freeze: baseline/control physical matching, complete learned decision records, initial-boundary fail-closed behavior, clear object-write audits, no runner exceptions, and isolated high-resolution rendering that leaves live `qpos`, `qvel`, actuator controls, and render dimensions unchanged. Sanity is implementation evidence and is excluded from the 50-seed study denominator. It was not used to tune accuracy. Pure tests additionally exercise actual production `advance()` authorization across eligible phases and predictions without running simulation or inference.

The sanity provenance records Python 3.12.3, MuJoCo 3.13.0, NumPy 2.4.4, Pillow 12.2.0, PyTorch 2.14.0, torchvision 0.29.0, CUDA 13.0, and an NVIDIA H100 NVL MIG 3g.47gb device with OSMesa rendering. Full machine/runtime provenance and the generated scene hash are retained in the structured artifacts.

The visualization stream was selected before outcomes: **environment 9001, model-training seed 2026**. It captures the initial scene, each of the six major execution boundaries, and the terminal scene. Boundary `qpos` snapshots are copied read-only during execution; afterward a separate copied model, data object, and renderer produce lossless 768×768 overhead PNGs. Exact raw 256×256 gate observations are saved alongside their decision metadata. Only the copied visualization model's offscreen dimensions change. Frame metadata includes simulation time, active step, completed steps, corresponding decision, failure, and provenance hashes.

The fixed artifact directory is `artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026`, with `manifest.json` identifying each saved frame. If this episode stops early, only reached boundaries and its terminal failure are retained; no replacement episode or fabricated later phase is permitted. Publication montage design is deferred. OOD closed-loop execution is outside this protocol.

## FACT: completed study and primary results

All **350/350 planned episodes** completed once, sequentially, with no seed exclusions, replacements, or reruns. Collection ran on 2026-09-29 from 03:32:15.974 to 04:47:35.068 UTC. The summed episode wall time was **4,508.505 s (75.142 min)**; the collection interval including shared startup/bookkeeping was 75.318 min. The frozen inputs passed their end-of-study hash checks. The reviewed analysis and methods implementation was committed as `0dcd94d` during collection; only synthetic data were used for its consistency tests, and no study setting was changed. All 26 gate, rendering-isolation, and statistical tests pass.

The complete [episode aggregate](../../artifacts/research/vla_closed_loop_50.json) has SHA-256 `6e6da4f9708bff7a1ad52e16d0c7c44fcc5b0e413cd28fe675a792e50a74a24e`. The [paired analysis](../../artifacts/research/vla_closed_loop_50_analysis.json) has SHA-256 `15fd3daa8d1f0ce61d44955554565af0183a842a1ccc0ae1e8b2eab215786d1d`; its implementation SHA-256 is `c66746398aea637a83a088247fa97d9ad96ece7e82ac423835e74ca506993b9e`. The aggregate retains paths and SHA-256 values for all 350 exclusive per-episode JSON files under `artifacts/research/vla_closed_loop_50_episodes/`. The analyzer verified every wrapper, population, frozen source/checkpoint hash, decision log, and visualization image/state hash before writing its result.

| Variant | Independent success | Success rate | Wilson 95% interval | Gate failures | Physical/controller failures | Mixed/other |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ungated | 47/50 | 94.00% | 83.783–97.939% | 0 | 3 | 0 |
| Oracle structural gate | 47/50 | 94.00% | 83.783–97.939% | 0 | 3 | 0 |
| VLA-42 | 47/50 | 94.00% | 83.783–97.939% | 0 | 3 | 0 |
| VLA-123 | 47/50 | 94.00% | 83.783–97.939% | 0 | 3 | 0 |
| VLA-2026 | 47/50 | 94.00% | 83.783–97.939% | 0 | 3 | 0 |
| VLA-3407 | 47/50 | 94.00% | 83.783–97.939% | 0 | 3 | 0 |
| VLA-7777 | 47/50 | 94.00% | 83.783–97.939% | 0 | 3 | 0 |

The two controls matched exactly on every preregistered structural field for all 50 seeds, including actions and post-physics state hashes. All seven variants had identical initial-state hashes and randomization within each seed. There were **zero direct-object-write violations in 1,451,030 checks** across 350 episodes and no runner exceptions. The additional [independent final integrity audit](../../artifacts/research/vla_closed_loop_final_audit.json) also found matching action and post-physics state hashes between each learned variant and the ungated baseline on every seed. All 3,663 previously tracked files from `bfa24ed` remain unchanged; the six unrelated untracked files were preserved.

### Matched comparisons

Each tuple below is **(both succeed, control only succeeds, VLA only succeeds, both fail)**. The two control comparisons are retained separately in the structured artifact, even though their observed tables coincide.

| Model | Versus ungated | Versus oracle | Difference versus either control | Exact McNemar p, each comparison | Holm-adjusted p, each comparison |
| --- | --- | --- | ---: | ---: | ---: |
| 42 | (47, 0, 0, 3) | (47, 0, 0, 3) | 0.00 pp | 1.000 | 1.000 |
| 123 | (47, 0, 0, 3) | (47, 0, 0, 3) | 0.00 pp | 1.000 | 1.000 |
| 2026 | (47, 0, 0, 3) | (47, 0, 0, 3) | 0.00 pp | 1.000 | 1.000 |
| 3407 | (47, 0, 0, 3) | (47, 0, 0, 3) | 0.00 pp | 1.000 | 1.000 |
| 7777 | (47, 0, 0, 3) | (47, 0, 0, 3) | 0.00 pp | 1.000 | 1.000 |

All ten comparisons have zero discordant pairs. The separate ungated-versus-oracle diagnostic is also (47, 0, 0, 3), 0.00 pp, p = 1. These are exact observed matches, **not a statistical demonstration of equivalence or noninferiority**.

### Failure attribution and recovery

The universally failed environment seeds are **9004, 9007, and 9043**. In every variant they completed all seven symbolic steps and achieved all four final object-goal checks with the drawer open, but the independent evaluator reported `handoff_complete=false`, `handoff_phase="awaiting_A"`, and `Independent evaluation failed: physical_handoff`. The evaluator recorded no forbidden collisions or other violations. Consequently these are physical/controller failures detected at **final independent evaluation**, with a handoff-certification deficit; they are not gate rejections or demonstrated failures of the gate's handoff-phase classification. The saved snapshots do not by themselves establish the underlying contact-dynamics cause, and no threshold or controller change was made to make these episodes pass.

Every variant made **52 recovery attempts** across 50 episodes, with 48 episodes needing recovery: 2 episodes had zero attempts, 44 had one, and 4 had two. Mean recovery was **1.04 attempts/episode**, sample SD across environments **0.348**, p50 1 and p95 2. Each variant's mean simulation time was **138.760 s**, sample SD **5.444 s**, p50 138.000 s and p95 154.500 s. All 350 episodes completed the seven symbolic steps; independent physical success, not symbolic completion or final appearance alone, determined the 47/50 primary endpoint.

### Gate decisions and latency

Each learned checkpoint made **300 decisions**, exactly six per episode. For every checkpoint, **100/300 (33.333%)** used `eligible_phase`, **200/300 (66.667%)** used `completed_phase_progress`, and **0/300** were rejected. Gate-rejection episode rate was **0/50 (0%)** for each model, including zero class-0 rejections. The predicted-to-expected rejection confusion matrices contain only zeros, so there is no observed gate-failure cluster at any phase. The structural control made 300 eligible-phase authorizations; the ungated baseline made none.

The following boundary mapping was observed on all 50 seeds for each of the five models:

| Eligible phase | Physical stage about to execute | Predicted phase | Acceptance reason |
| ---: | --- | ---: | --- |
| 1 | Drawer/mug | 1 | eligible_phase |
| 2 | Plate | 1 | completed_phase_progress |
| 3 | Spoon retrieval | 2 | completed_phase_progress |
| 4 | Handoff | 3 | completed_phase_progress |
| 5 | Spoon placement | 5 | eligible_phase |
| 6 | Fork placement | 5 | completed_phase_progress |

Thus legal progress authorization must not be presented as six-of-six exact next-skill classification: the graph supplied the successor on four of six boundaries.

| Variant | Decisions | Prediction mean ms | p50 ms | p95 ms | Mean episode wall s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ungated | 0 | — | — | — | 11.480 |
| Oracle structural gate | 300 | — | — | — | 11.417 |
| VLA-42 | 300 | 6.777 | 5.604 | 6.880 | 13.459 |
| VLA-123 | 300 | 5.464 | 5.506 | 6.692 | 13.495 |
| VLA-2026 | 300 | 5.498 | 5.523 | 6.585 | 13.471 |
| VLA-3407 | 300 | 5.462 | 5.502 | 6.490 | 13.400 |
| VLA-7777 | 300 | 5.468 | 5.497 | 6.554 | 13.447 |

The first VLA-42 prediction took **345.993 ms** and remains included as preregistered; this is the maximum recorded latency and raises that model's mean. The sequential order was fixed rather than randomized, so latency differences should not be attributed solely to model-training seed. Prediction latency excludes the overhead camera render; episode wall time includes it and other bookkeeping. The VLA-2026 visualization episode additionally includes the fixed offline high-resolution frame rendering.

Across the **five models**, mean ± **sample SD** is:

| Metric | Across-model mean ± sample SD |
| --- | ---: |
| Full-task success rate | 94.00% ± 0.00 pp |
| Gate-rejection rate | 0.00% ± 0.00 pp |
| Mean VLA decisions/episode | 6.000 ± 0.000 |
| Mean inference latency | 5.734 ± 0.584 ms |
| p50 inference latency | 5.526 ± 0.044 ms |
| p95 inference latency | 6.640 ± 0.153 ms |
| Mean recovery attempts/episode | 1.040 ± 0.000 |

These summarize five fits evaluated on the **same 50 environments**; they do not create 250 independent physical trials. Binary closed-loop outcomes agreed across all five models on **50/50 seeds**. There were 47 seeds with five learned-model successes, three with zero, and none with one through four. No seed showed model-training-seed outcome sensitivity, and no successful-baseline seed had a VLA rejection.

### Seed × variant outcome table

`S` = independently verified success; `P` = physical/controller failure at final handoff verification. No gate-failure or mixed/other outcomes occurred. Full failure, recovery, and completed-step metadata are in the analysis's `environment_seed_outcome_matrix`; numeric arrays for future plots are in `figure_data`.

| Environment seed | Ungated | Oracle | VLA-42 | VLA-123 | VLA-2026 | VLA-3407 | VLA-7777 | VLA successes / 5 |
| ---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | ---: |
| 9001 | S | S | S | S | S | S | S | 5 |
| 9002 | S | S | S | S | S | S | S | 5 |
| 9003 | S | S | S | S | S | S | S | 5 |
| 9004 | P | P | P | P | P | P | P | 0 |
| 9005 | S | S | S | S | S | S | S | 5 |
| 9006 | S | S | S | S | S | S | S | 5 |
| 9007 | P | P | P | P | P | P | P | 0 |
| 9008 | S | S | S | S | S | S | S | 5 |
| 9009 | S | S | S | S | S | S | S | 5 |
| 9010 | S | S | S | S | S | S | S | 5 |
| 9011 | S | S | S | S | S | S | S | 5 |
| 9012 | S | S | S | S | S | S | S | 5 |
| 9013 | S | S | S | S | S | S | S | 5 |
| 9014 | S | S | S | S | S | S | S | 5 |
| 9015 | S | S | S | S | S | S | S | 5 |
| 9016 | S | S | S | S | S | S | S | 5 |
| 9017 | S | S | S | S | S | S | S | 5 |
| 9018 | S | S | S | S | S | S | S | 5 |
| 9019 | S | S | S | S | S | S | S | 5 |
| 9020 | S | S | S | S | S | S | S | 5 |
| 9021 | S | S | S | S | S | S | S | 5 |
| 9022 | S | S | S | S | S | S | S | 5 |
| 9023 | S | S | S | S | S | S | S | 5 |
| 9024 | S | S | S | S | S | S | S | 5 |
| 9025 | S | S | S | S | S | S | S | 5 |
| 9026 | S | S | S | S | S | S | S | 5 |
| 9027 | S | S | S | S | S | S | S | 5 |
| 9028 | S | S | S | S | S | S | S | 5 |
| 9029 | S | S | S | S | S | S | S | 5 |
| 9030 | S | S | S | S | S | S | S | 5 |
| 9031 | S | S | S | S | S | S | S | 5 |
| 9032 | S | S | S | S | S | S | S | 5 |
| 9033 | S | S | S | S | S | S | S | 5 |
| 9034 | S | S | S | S | S | S | S | 5 |
| 9035 | S | S | S | S | S | S | S | 5 |
| 9036 | S | S | S | S | S | S | S | 5 |
| 9037 | S | S | S | S | S | S | S | 5 |
| 9038 | S | S | S | S | S | S | S | 5 |
| 9039 | S | S | S | S | S | S | S | 5 |
| 9040 | S | S | S | S | S | S | S | 5 |
| 9041 | S | S | S | S | S | S | S | 5 |
| 9042 | S | S | S | S | S | S | S | 5 |
| 9043 | P | P | P | P | P | P | P | 0 |
| 9044 | S | S | S | S | S | S | S | 5 |
| 9045 | S | S | S | S | S | S | S | 5 |
| 9046 | S | S | S | S | S | S | S | 5 |
| 9047 | S | S | S | S | S | S | S | 5 |
| 9048 | S | S | S | S | S | S | S | 5 |
| 9049 | S | S | S | S | S | S | S | 5 |
| 9050 | S | S | S | S | S | S | S | 5 |

### Saved visualization evidence

The preregistered seed-9001/model-2026 episode succeeded. Its [manifest and decision metadata](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json) retain **eight 768×768 RGB PNGs** and **six exact 256×256 gate observations**. Initial and phase-1 boundary snapshots share the same state, so the eight high-resolution files contain seven unique images. These are fixed-view boundary snapshots (with the terminal frame taken after execution), not direct proof of continuous motion or contact certification; part of the right arm is outside the camera field of view. No publication montage was made.

| Boundary | Simulation time s | High-resolution frame |
| --- | ---: | --- |
| Initial scene | 0.600 | [00_initial_overhead768.png](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/00_initial_overhead768.png) |
| Drawer/mug start | 0.600 | [01_drawer_mug_start_overhead768.png](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/01_drawer_mug_start_overhead768.png) |
| Plate start, after drawer/mug | 21.500 | [02_plate_start_after_drawer_mug_overhead768.png](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/02_plate_start_after_drawer_mug_overhead768.png) |
| Spoon retrieval start, after plate | 40.500 | [03_retrieval_start_after_plate_overhead768.png](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/03_retrieval_start_after_plate_overhead768.png) |
| Handoff start, after retrieval | 68.500 | [04_handoff_start_after_retrieval_overhead768.png](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/04_handoff_start_after_retrieval_overhead768.png) |
| Spoon placement start, after handoff | 84.000 | [05_spoon_placement_start_after_handoff_overhead768.png](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/05_spoon_placement_start_after_handoff_overhead768.png) |
| Fork start, after spoon placement | 109.000 | [06_fork_start_after_spoon_placement_overhead768.png](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/06_fork_start_after_spoon_placement_overhead768.png) |
| Terminal scene | 138.000 | [07_terminal_overhead768.png](../../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/07_terminal_overhead768.png) |

## INFERENCE

The frozen learned progress/skill gate was **practically compatible with this clean bounded closed-loop task**, with no observed success-rate degradation relative to deterministic execution: every model and both controls succeeded on the same 47/50 seeds. There was no observed training-seed sensitivity in binary task outcomes or gate rejection. The structural callback itself also preserved the recorded physical execution exactly.

The earlier **97.333% fresh offline record accuracy** is now complemented by **94% independently verified closed-loop success**, equal to the physical baseline in this study. This supports clean-domain integration, but is not a numerical conversion of record accuracy into task reliability: the units, observation pipeline, and acceptance semantics differ. In particular, two thirds of decisions relied on the already-frozen completed-phase-plus-DAG-successor rule. Neither successful gate authorization nor completed symbolic steps certify physical handoff. This remains a learned task-specific authorization component embedded in deterministic execution, **not end-to-end learned robotic control**.

## RISK

The remaining observed weakness is independent physical-handoff certification: three matched seeds failed it even though all final placements and symbolic steps completed. The causal contact-dynamics explanation is unresolved by these endpoint records. Fifty matched environments give finite precision (success Wilson interval 83.783–97.939% per variant); zero observed gate rejections and p = 1 with zero discordance are not proof of zero rejection risk, equivalence, or noninferiority. Five fitted models sharing those environments do not increase the independent environment denominator to 250.

This nominal simulation distribution does not establish performance under camera corruption, language shift, novel objects, different tasks, hardware, or uncontrolled deployment. The prior Phase 3B offline contrast and language sensitivity remains relevant; identical clean closed-loop outcomes do not erase it. Timing is hardware-, rendering-, and fixed-order-dependent, and the preregistered inclusion of the first-call outlier should be retained in any later paper summary.

## PROPOSED — not executed

A **small, separately preregistered matched OOD closed-loop study is scientifically justified**, prioritizing an already-defined visual shift such as contrast from Phase 3B while keeping all five checkpoints, gate semantics, controls, recovery, and evaluator frozen. Its purpose would be to test whether the previously observed offline vulnerability causes fail-closed rejections or reduced physical success at actual decision boundaries. Choose fresh seeds and a bounded condition set before execution; do not tune perturbations or select the best checkpoint after outcomes. This is a proposal only. Phase 4 stops after committing and pushing the verified 350-episode milestone; **no OOD closed-loop episode was run**.
