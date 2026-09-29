# Journal-paper evidence matrix — Phase 6

## Scope and inventory

Source-of-truth cutoff: **`c8e921ab56bce3022381b2120b9363cb25359407`**, “Complete targeted VLA closed-loop contrast study.” Local research-paper and live private research/main matched before synthesis. This phase inspects saved evidence only; it runs no simulation, training or inference and changes no experimental file. “Committed” below means present in that Git tree; “local-only” means inspected existing ignored data that a fresh clone will not receive. Local evidence is not silently promoted into the committed research record.

At the cutoff the repository tracks **4,207 entries: 4,206 file blobs and one vendor submodule**, including **8 research notes**, **16 research protocol/configuration/template files**, **30 top-level research JSONs**, **470 Phase-4/5 episode JSONs**, **24 OOD condition JSONs**, five corrected VLA checkpoints with per-model metrics/provenance, **3,360 fresh JPEGs**, and both preregistered visualization streams. It also contains historical implementation notes, device benchmarks, learned-contact summaries, source-collection records and relevant evaluation/training scripts. These counts are an inventory, not an experimental sample size.

The eight prior research notes are [split audit](vla-reproducibility-audit.md), [five-model reproducibility](vla-five-seed-reproducibility.md), [fresh holdout](vla-fresh-holdout.md), [offline OOD](vla-ood-robustness.md), [clean closed loop](vla-closed-loop-five-seed.md), [contrast closed loop](vla-closed-loop-contrast.md), [dwell development](experiment-8c-dwell-development.md) and [dwell confirmation](experiment-8c-dwell-confirmation.md). Their historical “proposed next” sections describe their own milestones, not outstanding commands. Current structured artifacts and later corrections supersede stale statements: the original test has four represented trajectories, fresh JPEGs are tracked, and the old prototype's loss used test-label counts.

Protocol coverage: `eval/research/` contains baseline/sanity, robustness/sanity, fork-development, handoff-regrasp development, readiness threshold/confirmation seeds, dwell confirmation seeds/protocol, five-model training, fresh holdout, OOD protocol/paraphrase templates, clean closed-loop and contrast closed-loop protocols. The corresponding runners/analyzers were inspected with their saved outputs. Detailed field selectors, raw checks and historical source hashes are in the [recovery evidence audit](paper-recovery-evidence-audit.md) and [VLA evidence audit](paper-vla-evidence-audit.md). [Statistical audit](paper-statistical-audit.md) controls interpretation; [claim ledger](paper-claim-ledger.md) controls wording.

## A. Adaptive recovery benefit

- **Proposed claim:** bounded monitored recovery improves success over disabled recovery and blind retry on the matched saved nominal block.
- **Experiments/sources:** local-only `artifacts/research/recovery_comparison_100.json`, `baseline_100.json`; committed `eval/research/baseline_100.yaml`, `scripts/evaluate_recovery_comparison.py`, `scripts/evaluate_full_task.py`. Select each mode's per-seed success and randomization fields; hashes/precise selectors in the recovery audit. Older 9/10→10/10 evidence in [adaptive recovery](../adaptive-recovery.md) is a separate revision.
- **Exact evidence:** none **15/100**, blind **15/100**, adaptive **96/100**; blind → adaptive tuple (both, blind-only, adaptive-only, neither) **(15, 0, 81, 4)**, **+81 pp**, exact two-sided McNemar **p = 8.2718061×10⁻²⁵**. Adaptive Wilson 95% interval: **90.163–98.434%**; for 15/100: **9.306–23.284%**.
- **Independent unit/statistics:** 100 matched environment seeds, not 300 independent scenes; retrospective paired check, not prospectively frozen confirmatory inference.
- **Important limitation:** raw results are local-only; Git commit `c026d68` postdates their saved timestamps. No persistent memory was supplied, so this does not measure cross-episode memory learning. Nominal single-task controller only.
- **Allowed wording:** “In the retained local 100-seed matched study, bounded adaptive recovery increased observed success from 15% to 96%; raw-source archival remains pending.” **Overclaim:** “A learned recovery policy generalizes with 96% reliability” or “preregistered committed confirmation.”

## B. Recovery candidate ablations

- **Proposed claim:** candidate registry choice affects bounded recovery outcomes, but selector superiority is only partially supported.
- **Experiments/sources:** local-only `artifacts/research/recovery_candidate_ablation_100.json`, the A baseline; committed `scripts/research_recovery_candidate_ablation.py`, `src/mise/supervisor.py`, `src/mise/full_task.py`.
- **Exact evidence:** direct-only **86/100**, cautious-only **93/100**, default adaptive **96/100**; respective Wilson 95% intervals **77.863–91.474%**, **86.250–96.568%**, **90.163–98.434%**. Direct → adaptive **(86, 0, 10, 4)**, +10 pp, p = **0.001953125**; cautious → adaptive **(93, 0, 3, 4)**, +3 pp, p = **0.25**. Direct → cautious **(85, 1, 8, 6)**, +7 pp, p = **0.0390625**, unadjusted exploratory.
- **Independent unit/statistics:** same 100 matched environments; Wilson for each proportion, exact paired tests reconstructed from saved outcomes; no preregistered multiplicity family.
- **Important limitation:** direct/cautious-only replace the **entire registry**, also removing the default fork candidate. This is not a clean ablation of ranking alone. Baseline reuse and local-only archive caveats apply.
- **Allowed wording:** “Restricted candidate registries achieved 86% and 93% versus 96% for the default registry in this matched block.” **Overclaim:** “Cost ranking is independently proven optimal/superior to every candidate.”

## C. Perturbation robustness

- **Proposed claim:** full-task success degrades sharply as the frozen physical-scene randomization envelope expands.
- **Experiments/sources:** committed [severity result](../../artifacts/research/robustness_severity_100.json), `variants['1.0x'..'4.0x'].results`, `eval/research/robustness_100.yaml`, `scripts/research_robustness_severity.py`.
- **Exact evidence:** **91/100, 62/100, 31/100, 12/100** at 1×, 2×, 3×, 4×. Wilson 95% intervals: **83.774–95.193%, 52.210–70.902%, 22.780–40.626%, 6.999–19.812%**.
- **Independent unit/statistics:** 100 base environment seeds repeated across four severities; per-severity intervals, descriptive degradation; do not pool 400 repeated conditions as independent environments.
- **Important limitation:** severity jointly scales bounded position, mass, and friction perturbations. The 1× nominal block uses seeds 3001–3100, whereas A uses 2001–2100; its 91% is not interchangeable with A's 96%. Initial Git history does not establish pre-outcome preregistration. Historical [50-case family stress](../evidence/full-task-stress-7000-summary.json) is separate: lighting 9/10, background 10/10, physical 10/10, shape 0/10, combined 0/10 (29/50 total under another revision).
- **Allowed wording:** “Observed robustness is bounded and degrades under the specified joint perturbations.” **Overclaim:** “Robust to unseen objects/real-world shifts.”

## D. Visibility diagnostic

- **Proposed claim:** bypassing the particular RGB visibility failure does not rescue aggregate full-task success in this diagnostic.
- **Experiments/sources:** committed [visibility ceiling](../../artifacts/research/perception_visibility_ceiling_100.json), `scripts/research_perception_visibility_ceiling.py`, compared per seed with C; `variants[level].episodes_using_oracle_fallback` and `oracle_fallback_calls`.
- **Exact evidence:** success remains **91/62/31/12 per 100**, with fallback used in **0/4/26/41 episodes** and **0/4/37/60 calls** across the four severities.
- **Independent unit/statistics:** paired environment at each severity. Per-seed success outcomes also match in all four blocks, with zero discordance; this is not equivalence or proof of identical every-field execution.
- **Important limitation:** diagnostic privileged fallback is not deployable perception and is not a perfect all-sensing oracle. Other physical failures can remain downstream. Do not substitute the separate local exploratory `perception_ceiling_100.json` for this committed experiment.
- **Allowed wording:** “This visibility fallback alone did not improve full-task success.” **Overclaim:** “Perception is not a bottleneck” or “oracle perception proves physical optimality.”

## E. Fork failure mechanism

- **Proposed claim:** selected fork failures exhaust registered recovery options; tested orientation/budget changes did not improve task outcomes.
- **Experiments/sources:** committed [fork traces](../../artifacts/research/fork_recovery_trace.json), [fork development](../../artifacts/research/fork_recovery_dev_10.json), `scripts/research_fork_recovery_trace.py`, `scripts/research_fork_dual_orientation.py`, `eval/research/fork_recovery_dev_10.yaml`.
- **Exact evidence:** **36 selected severity × seed cases**, **28 unique seeds**, **72 handler calls**: 36 schedule a recovery and 36 reject because the fork candidate was already attempted. All four development variants (`current_55`, `alternate_55`, `current_75`, `dual_75`) have identical per-seed success outcomes, **3/10 at 3× and 1/10 at 4×**, not a demonstrated fix.
- **Independent unit/statistics:** selected failure cases and repeated development environments; descriptive mechanism counts, not population-rate estimates or 72 independent trials.
- **Important limitation:** selection is conditioned on failure and variants also differ in budgets/available motions. Exhaustion explains the observed stop, not a universal mechanical impossibility.
- **Allowed wording:** “Trace evidence and negative development ablations delimit this fork recovery mechanism.” **Overclaim:** “Alternate grasp orientation solves fork failure” or “all fork failures have one proven cause.”

## F. Handoff failure mechanism

- **Proposed claim:** receiver retention is a dominant failure pattern in the selected historical handoff traces.
- **Experiments/sources:** committed [handoff traces](../../artifacts/research/handoff_trace.json), `results[].classification`, `held_pattern_frames`, `trace`; `scripts/research_handoff_trace.py`, source C.
- **Exact evidence:** among **50 selected severity × seed failures / 28 unique seeds**, **39** are `B_never_retained_after_A_release`, **8** `B_retention_seen_but_not_certified`, **3** `B_never_established_dual_grasp`.
- **Independent unit/statistics:** selected case taxonomy; no inferential population CI from repeated/selected traces.
- **Important limitation:** privileged contact state is offline diagnostic ground truth. Later M/N handoff-certification failures lack equivalent segment traces; their shared root cause is not established.
- **Allowed wording:** “In this selected failure set, absent receiver retention after donor release was the most frequent recorded pattern.” **Overclaim:** “78% of all handoffs fail this way” or “the same mechanism explains every clean closed-loop failure.”

## G. Proprioceptive handoff-readiness signal

- **Proposed claim:** a frozen robot-joint variability threshold predicts retention-related certification on reached-handoff episodes, without proving an effective corrective intervention.
- **Experiments/sources:** committed [development](../../artifacts/research/handoff_proprioception_dev_2x.json), [confirmation raw](../../artifacts/research/handoff_readiness_confirm_100.json), [summary](../../artifacts/research/handoff_readiness_confirm_summary.json), `eval/research/handoff_readiness_threshold.yaml`, `scripts/research_handoff_proprioception.py`; separate [regrasp development](../../artifacts/research/handoff_gate_dev_20.json).
- **Exact evidence:** feature = actual receiver gripper-joint SD over the last 10 original grasp frames; secure if **≤ 0.003489705660270892**. Development: 94 reached, **TP 58 / FP 0 / TN 24 / FN 12**. Confirmation: 93/100 reached, **TP 56, FP 0, TN 27, FN 10**; sensitivity **56/66 = 84.848%** (Wilson 95%: 74.307–91.556%), specificity **27/27 = 100%** (87.544–100%), balanced accuracy **92.424%**. Regrasp development task/certified success: baseline **14/20**, always-regrasp **0/20**, gated **12/20**; eight gated interventions/stops.
- **Independent unit/statistics:** environment conditional on reaching the feature window; threshold selected only on development, then frozen. Confirmation passes point-estimate criteria, not a lower-CI specificity guarantee.
- **Important limitation:** prediction is not causal control improvement; regrasp is negative evidence. Raw collector `development_only: true` is stale for the confirmation file; the frozen protocol/summary establish its role. No privileged runtime feature.
- **Allowed wording:** “The frozen proprioceptive signal retained useful conditional discrimination.” **Overclaim:** “It guarantees a secure grasp” or “readiness gating fixes handoff.”

## H. Dwell development and failed confirmation

- **Proposed claim:** a promising development intervention did not meet its frozen confirmatory efficacy criterion.
- **Experiments/sources:** committed [development result](../../artifacts/research/handoff_stability_dwell_dev_20.json)/[analysis](../../artifacts/research/handoff_stability_dwell_dev_20_analysis.json), [confirmation](../../artifacts/research/handoff_dwell_confirm_100.json)/[analysis](../../artifacts/research/handoff_dwell_confirm_100_analysis.json), `eval/research/handoff_dwell_confirm_protocol.yaml`, dwell runner and two analyzers.
- **Exact evidence:** development baseline **14/20**, always/gated **17/20**, +15 pp, p = 0.25; gated 8 versus always 20 holds. Confirmation handoff: **68/93 baseline, 72/93 always, 73/93 gated**; primary baseline → gated **(66, 2, 7, 18)**, **+5.376 pp**, **p = 0.1796875**, failing the positive-effect / p < 0.05 rule. Full-task: **63/100, 70/100, 68/100**; gated 33 versus always 93 holds.
- **Independent unit/statistics:** the same 93 reached-handoff environments for the primary matched analysis; all 100 for the task endpoint. Wilson intervals per variant and exact McNemar; secondary comparisons exploratory, no equivalence design.
- **Important limitation:** two baseline certifications were lost; fewer inserted holds do not prove equivalent efficacy or lower total runtime. Seeds 7001–7010 overlap older different-distribution stress work; new to this dwell protocol, not globally unused.
- **Allowed wording:** “The gated dwell's positive point estimate did not confirm improvement.” **Overclaim:** “Dwell reliably improves handoff” or “64.5% faster with equal efficacy.”

## I. VLA split integrity and contamination correction

- **Proposed claim:** exact split identity checks passed, but test-label contamination in the historical objective required correction.
- **Experiments/sources:** committed [split audit](../../artifacts/research/vla_split_audit.json), `scripts/audit_vla_planner_split.py`, dataset builder/trainer, corrected code commit `59403dc`, ready protocol `34e0084`.
- **Exact evidence:** represented source trajectories **20 train / 5 validation / 4 test** (29 total); records **8,382 / 2,121 / 1,665**; unique images **2,794 / 707 / 555** (4,056 total). Zero cross-split exact trajectory/seed/image/path/hash/command-pair overlap. Test source 62001 failed and is omitted. Historical loss used global class counts; corrected five-model training uses only training counts.
- **Independent unit/statistics:** trajectories govern split independence; exact hash audit, not a near-duplicate statistical test.
- **Important limitation:** no cross-trajectory perceptual-similarity guarantee; the old test was already inspected. Corrected training does not retrospectively rehabilitate prototype accuracy or create a pristine test set.
- **Allowed wording:** “Trajectory-level exact identity isolation was verified and objective-level label contamination corrected before the five-model study.” **Overclaim:** “No leakage ever occurred.”

## J. Five-seed VLA reproducibility

- **Proposed claim:** corrected training gives stable measured offline performance across five fixed model seeds on the known bounded test.
- **Experiments/sources:** committed [aggregate](../../artifacts/research/vla_five_seed_reproducibility.json), `artifacts/models/vla_planner_multiseed/seed_<seed>/` metrics/provenance/checkpoints, training protocol/runner/analyzer.
- **Exact evidence:** model seeds **42, 123, 2026, 3407, 7777**; accuracy, macro recall, and macro F1 each **1.0**, mean **1.0 ± 0.0 model SD** on 1,665 records / four trajectories. Each dedicated visual intervention uses 555 records: original-label accuracy **0%** after different-phase substitution; matching/blocked/paired-language scores **100%**. Selected epochs, in the listed model-seed order: **2, 3, 2, 2, 2**.
- **Independent unit/statistics:** five model fits for stochastic sensitivity; the same four source test trajectories; mean/sample SD descriptive, not an independent-frame CI.
- **Important limitation:** repeated narrow, previously inspected dataset; perfect scores do not establish broad generalization. Local deterministic smoke does not guarantee bitwise cross-hardware reproducibility.
- **Allowed wording:** “Stable across five training runs on this fixed test.” **Overclaim:** “Perfect general VLA reasoning across independent deployments.”

## K. Fresh trajectory-level holdout

- **Proposed claim:** the frozen gate generalizes imperfectly to separately collected nominal trajectories.
- **Experiments/sources:** committed [fresh audit](../../artifacts/research/vla_fresh_holdout_audit.json), [five-model aggregate](../../artifacts/research/vla_fresh_holdout_five_seed.json), five per-seed results, fresh records/JPEGs, `eval/research/vla_fresh_holdout_protocol.yaml`, collector/auditor/evaluator/analyzer.
- **Exact evidence:** **25 attempted, 24 represented** trajectories; failed source **8024**; **3,360 images / 10,080 records**. Accuracy **97.333% ± 0.013 pp model SD**, macro recall **96.333% ± 0.012 pp**, macro F1 **96.926% ± 0.012 pp**; **0/24 perfect trajectories per model**, Wilson 95% interval **0–13.80%**. Handoff-class recall **87.5%**; trajectory-mean accuracy range **96.860–97.749%**.
- **Independent unit/statistics:** 24 source trajectories, five repeated fitted models; exact overlap zero against the original split; per-trajectory distribution and model SD, not a frame-binomial CI.
- **Important limitation:** success-conditioned, same task and bounded nominal distribution; the failed source contributes no VLA records. Large raw source archives remain local, but all 3,360 derived JPEGs are tracked.
- **Allowed wording:** “High but imperfect performance on fresh nominal trajectories.” **Overclaim:** “97.333% physical task success” or “25 independent VLA test trajectories.”

## L. Controlled offline OOD robustness

- **Proposed claim:** frozen shifts reveal substantial visual/language weaknesses and model sensitivity hidden by clean scores.
- **Experiments/sources:** committed [OOD aggregate](../../artifacts/research/vla_ood_five_seed.json), [input audit](../../artifacts/research/vla_ood_input_audit.json), [failure examples](../../artifacts/research/vla_ood_failure_examples.json), 24 `vla_ood_per_condition/<condition>.json` files; OOD protocol/templates and common/evaluator/analyzer scripts.
- **Exact evidence:** 24 new conditions × 5 models, each with 10,080 records on 24 trajectories. Clean **97.333%**; strong contrast **60.306% ± 12.502 pp model SD**, drop **37.028 pp**; strong blur **80.067%**, strong brightness **85.611%**, language set 3 **87.855%**, strong combined **78.992%**. Moderate contrast **97.575%**. Strong-contrast per-model range **48.641–80.377%**; all 24 trajectory-level five-model means below 90%.
- **Independent unit/statistics:** the same 24 trajectories; descriptive model SD, class/trajectory matrices and fixed degradation thresholds; no frame significance tests or interaction claim for combined residuals.
- **Important limitation:** six fixed camera families, three paraphrase sets, one combined family—not arbitrary OOD. No clean per-record prediction array was saved, so OOD errors cannot be labeled individually newly induced. Model 2026's strong-contrast accuracy of 80.377% is not the five-model mean.
- **Allowed wording:** “Severe contrast is the largest measured offline degradation among the tested conditions.” **Overclaim:** “Universal camera robustness” or “proved closed-loop safety from offline accuracy.”

## M. Matched clean closed-loop VLA evaluation

- **Proposed claim:** the frozen learned gate is compatible with this clean physical execution envelope across five fitted models.
- **Experiments/sources:** committed [350-episode aggregate](../../artifacts/research/vla_closed_loop_50.json), [analysis](../../artifacts/research/vla_closed_loop_50_analysis.json), [final audit](../../artifacts/research/vla_closed_loop_final_audit.json), 350 episode wrappers, seed/sanity audits, protocol and runner/analyzer; fixed seed-9001/model-2026 visualization manifest.
- **Exact evidence:** 50 seeds **9001–9050**, seven variants; ungated, structural, and each of five learned variants achieve **47/50 = 94%**, Wilson 95% interval **83.783–97.939%**. Ten learned-versus-control tuples **(47, 0, 0, 3)**, Δ 0 pp, raw/Holm **p = 1**. Each model has 300 decisions: 100 eligible-phase acceptances, 200 completed-progress acceptances, 0 rejects. Shared physical failures: **9004, 9007, 9043**; zero direct-write violations in **1,451,030 checks**. Across-model mean prediction latency **5.734 ± 0.584 ms**; fixed order and first calls retained.
- **Independent unit/statistics:** 50 environments, not 250 independent learned-model trials; five-model sample SD; exact paired tests with a ten-test Holm family.
- **Important limitation:** no learned benefit or necessity demonstrated; four of six boundaries rely on the DAG successor after a completed-phase prediction. Physical handoff certification fails despite completed steps; endpoint logs do not prove the root cause.
- **Allowed wording:** “No observed clean success degradation in the matched 50-environment study.” **Overclaim:** “Statistically equivalent,” “VLA improves reliability,” or “six-of-six next-skill accuracy.”

## N. Targeted contrast closed-loop study

- **Proposed claim:** the offline contrast weakness translates into a system-level failure boundary for one prespecified checkpoint.
- **Experiments/sources:** committed [120-episode aggregate](../../artifacts/research/vla_closed_loop_contrast.json), [analysis](../../artifacts/research/vla_closed_loop_contrast_analysis.json), [final audit](../../artifacts/research/vla_closed_loop_contrast_final_audit.json), 120 episode wrappers, protocol/seed/sanity audits, runner/support/analyzer, and exact seed-9101 gate frames.
- **Exact evidence:** 30 seeds **9101–9130**, model **2026**, clean identity / moderate factor **0.5** / strong factor **0.25**. Ungated, clean, and moderate each **29/30**, Wilson 95% interval **83.330–99.409%**; strong **0/30**, Wilson **0–11.351%**. Clean → moderate tuple **(29, 0, 0, 1)**, Δ 0 pp, p = 1; clean → strong **(0, 29, 0, 1)**, **−96.667 pp**, exact p = **3.7252903×10⁻⁹**, Holm p = **7.4505806×10⁻⁹**. All 30 strong episodes reject at phase 4, predicted 2 / latest completed 3, zero WAIT; clean/moderate have zero rejects. Physical failure **9111** is shared by the first three variants. Direct-write audit: **434,595 checks**, 0 violations.
- **Independent unit/statistics:** 30 matched environments and one checkpoint; two-test Holm family. Contrast affects gate input only; initial scenes, common controller prefixes, and raw images match. Prediction mean/p50/p95 in ms: clean **6.756 / 4.761 / 5.710**, moderate **4.420 / 4.257 / 5.267**, strong **4.464 / 4.275 / 5.521**.
- **Important limitation:** 30 gate stops but 29 additional task failures; strong stops before physical handoff. Not five-model OOD, controller-camera OOD, arbitrary language, or end-to-end learned control. Moderate nonsignificance is not equivalence.
- **Allowed wording:** “Strong gate-only contrast degradation caused fail-closed rejections and reduced task completion for the prespecified model.” **Overclaim:** “Every VLA fails under real camera shifts” or “strong contrast improves physical reliability because no later failures occurred.”

## O. Intel/OpenVINO deployment evidence

- **Proposed claim:** the historical VLA inference component ran on three recorded Intel devices with measured latency.
- **Experiments/sources:** committed [benchmark](../evidence/intel/intel_vla_openvino_benchmark.json), `results[]` timing/device/iteration fields, `scripts/benchmark_vla_intel.py`; local-only `artifacts/models/vla_planner_v1/openvino/model_manifest.json` binds the IR to the prototype checkpoint. Benchmark SHA-256: `a71f3b2f4d70e3693ddd090aa7c740622f6c8f6d5c37c515117b11d2627b838c`; local manifest SHA-256: `085bcd8310aea534760e45bff105cc7016d9425dc4ec0d52ca528bb473c8a374`.
- **Exact evidence:** Core Ultra 7 155H CPU / Arc iGPU / AI Boost NPU p50 **7.354 / 0.963650 / 2.078500 ms**, p95 **11.468480 / 1.314270 / 2.900525 ms**; 30 warmups, 300 timed calls per device; 50 deterministic samples per device scored 100%. Local 30-sample export parity is 100%, maximum logit error **2.861022949×10⁻⁶**.
- **Independent unit/statistics:** one historical model/machine and repeated prepared-input calls; descriptive component timing, not independent deployment trials; no efficacy CI.
- **Important limitation:** IR hashes `55b43178…` / `1d6604bf…` match the local manifest from contaminated prototype checkpoint `d0666bf0…`, not corrected models. Sample accuracy is not clean held-out research evidence. Precision fields are hints; timing excludes images/preprocessing/physics; no real-robot or current-model Intel closed-loop claim. Older Intel handoff notes are historical and do not negate the later component benchmark.
- **Allowed wording:** “The historical exported classifier achieved 0.964 ms median compiled-model inference on the recorded Arc iGPU setup.” **Overclaim:** “The current five-model-validated system runs at 993 robot tasks/s.”

## P. Failed ACT learned-policy baseline

- **Proposed claim:** low offline imitation error did not yield a successful full-table learned-policy smoke test; keep this negative development evidence distinct from mug-only learning.
- **Experiments/sources:** committed `README.md` capability boundary and `scripts/evaluate_full_task_policy.py`, `train_full_task.py`, `train_full_task_v2.py`, `src/mise/learned_full_task_controller.py`; local-only `artifacts/eval/full_task_smoke_63000.json` and `full_task_v2_smoke_63000.json`, each model's `training_metrics.jsonl` / `training_manifest.json`.
- **Exact evidence:** v1 and v2 each **0/1** on **the same seed 63000**, despite `controller_done=true`; no observed arm-A drawer contact, no retrieved utensils, handoff `awaiting_A`. Both have 4,131 actions / 139.3 simulation seconds; minimum validation action MAE **0.010068130 rad (v1, step 8000)** and **0.009804491 rad (v2, step 7250)** on 7,050 correlated validation observations. No quantitative full-task learned superiority result.
- **Independent unit/statistics:** one environment, two development models; no meaningful comparative test. Separate committed [historical contact attempts](../evidence/final-audit-experiments.json) are mug-only **2/10, 1/5, 0/5**; the [action-context mug study](../evidence/learned-act-context-validation.json) reports **10/10** on fresh mug seeds 50000–50009 plus one smoke seed 50010. Do not merge them with full-table ACT.
- **Important limitation:** full-table raw smokes, weights, and training logs are local-only; a failed smoke is not a strong matched state-of-the-art baseline or proof that learned policies cannot work. Validation frames are not independent episodes.
- **Allowed wording:** “Two local full-table ACT development candidates failed the retained smoke environment, so successful task results use deterministic motor execution.” **Overclaim:** “MISE statistically outperforms ACT,” “all learned motor control failed,” or “mug 10/10 proves learned full-table control.”

Local full-table evidence SHA-256 values: v1 smoke `150bf590f241052a6f49397724013a32476e2819365d559e6d3397713d6a428c`; v2 smoke `9ca38cb2136943b2a82d5e300ad040da48b7627b1d273d90713dd1af15373e9e`; v1 metrics `7c147becc75f265f606adb99ef67f872aa91375a70306a41a9020aa1b426b401`; v2 metrics `6e654e3b4a414c9052398d1ce5ec4ee46498970c3fb34ac5ed73a0b31d54ee51`. These document the inspected files without changing or archiving them.

## Package decision and use

The [outline](paper-outline.md) connects this inventory to the proposed paper story. Recommend **nine figures** (two manual draw.io diagrams, seven programmatic evidence figures) and **five core tables plus one optional deployment table**; no final figure is generated in Phase 6. The [reviewer-risk audit](paper-reviewer-risk-audit.md) recommends beginning a bounded systems/analysis draft now, with no new experiment required before writing. Local-only archival and an external literature review remain separate pre-submission work; this documents-only commit does neither automatically.

Phase-6 integrity check: all **4,206 pre-existing tracked file blobs** match `c8e921a` byte-for-byte; the remaining tracked entry is the vendor submodule. Only nine new synthesis documents are included.
