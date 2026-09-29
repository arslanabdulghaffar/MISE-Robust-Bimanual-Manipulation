# Paper table plan: exact values with auditable denominators

Evidence baseline: research HEAD `c8e921a`. This plan specifies six tables; it does not alter saved results or authorize experiments. Tables should be generated programmatically from existing structured sources, with manuscript formatting applied afterward. No table needs manual recreation in draw.io. Figures in the [figure plan](paper-figure-plan.md) show structure and variation; the tables below hold exact estimates, matched counts, statistical scope, and provenance. The [statistical audit](paper-statistical-audit.md) controls units and inferential wording.

For all tables, retain full precision in the extraction source and round only for display. State whether percentages use episodes, represented source trajectories, frames/commands, or model seeds. A dash means not applicable or unavailable, never zero. Do not pool the same environment across models as independent trials. Statistical intervals and multiplicity families must retain their original definitions. Any descriptive recalculation from frozen records must be labeled as such, not described as a preregistered saved test.

## Table 1 — Component responsibilities and information boundaries

**Question/section:** Which part of MISE is learned? System design and claim scope.

**Rows:** Bounded instruction parser and DAG validator; learned RGB/text progress gate; deterministic phase-authorization logic; camera-guided IK/motion executor; online visual verification; bounded adaptive recovery; independent physical evaluator; direct-object-write audit. Include the optional proprioceptive readiness/dwell research intervention as a separately marked research-only row, not as part of the frozen Phase-4/5 production controller.

**Columns:** Component; learned versus deterministic/research-only; input available at runtime; output/decision; allowed privileged input; evidence/source; excluded claim. In particular, the parser constructs the task DAG, the classifier returns one of seven task-specific classes, and the graph—not the classifier—supplies the legal successor. The independent evaluator may inspect physical state/contact labels but does not feed those labels back into the policy. The “oracle” callback is an eligible-DAG-phase structural control, not an intelligent privileged manipulation policy.

**Exact sources:** `src/mise/planner.py` → `RuleBasedPlanner.plan`, `validate_plan_graph`; `src/mise/full_task.py` → `validate_full_plan`, `FullTaskController.advance`, `_prepare_step`, `_verify_step`; `src/mise/learning/vla_runtime.py`; `src/mise/full_vision.py`; `src/mise/recovery_memory.py`; `src/mise/supervisor.py`; `src/mise/evaluation.py`; `eval/research/vla_closed_loop_50_protocol.yaml` → `models`, `authorization`, `variants`, `integrity`; `eval/research/handoff_readiness_threshold.yaml`; `eval/research/handoff_dwell_confirm_protocol.yaml`.

**Takeaway/nonduplication:** Figure 1 depicts data flow; this table makes the learned/deterministic and privileged/nonprivileged contract explicit. Do not use labels such as “VLM planner” or “learned robot policy” without the task-specific gate qualification.

## Table 2 — Recovery strategies and candidate-set ablations

**Question/section:** What are the exact nominal matched effects of recovery and candidate restrictions? Recovery results.

**Block A rows/columns:** No recovery, bounded blind retry, adaptive, direct-only, cautious-only; successes/100, Wilson 95% interval, recovery-attempt count where preserved, and source/archival status. Verified successes are 15, 15, 96, 86, and 93. Candidate restrictions change the registry, including the default fork candidate, so they are not a pure ablation of ranking with an otherwise identical candidate set.

**Block B:** Compact matched comparison rows, ordered as control→adaptive. Columns: both succeed; control-only; adaptive-only; neither; effect in percentage points; exact two-sided McNemar p; exploratory status. Recomputed directly from frozen per-seed success records:

| Comparison | Both | Control only | Adaptive only | Neither | Adaptive − control (pp) | Raw exact p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| None → adaptive | 15 | 0 | 81 | 4 | +81 | 8.2718061255e−25 |
| Blind retry → adaptive | 15 | 0 | 81 | 4 | +81 | 8.2718061255e−25 |
| Direct-only → adaptive | 86 | 0 | 10 | 4 | +10 | 0.001953125 |
| Cautious-only → adaptive | 93 | 0 | 3 | 4 | +3 | 0.25 |

**Exact sources/selectors:** `artifacts/research/recovery_comparison_100.json` → `variants.{none,blind_retry,adaptive}.{successes,total,wilson95,recovery_attempts,results}`, matching `results[].{seed,success}`. `artifacts/research/recovery_candidate_ablation_100.json` → `variants.{direct_only,cautious_only}.{successes,total,wilson95,results}`. These p-values are a synthesis-stage deterministic recalculation, **not preexisting saved inferential fields**; use twice the smaller Binomial(0.5) discordance tail, capped at one. Each comparison has 100 paired environment seeds. No preregistered multiplicity family has been established for these historical comparisons; report exploratory raw tests rather than inventing confirmatory status. Do not infer candidate-specific recovery-attempt totals if absent from the artifact.

**Archival blocker:** Both JSONs are local-only/untracked at this baseline; do not present them as committed reproducible raw evidence. Figure 4a and this table are provisional pending preservation/provenance reconciliation of the existing files. This phase does not rerun them or silently add them to the repository.

**Takeaway/nonduplication:** Exact nominal evidence favors adaptive over none/blind/direct-only, whereas three gains over cautious-only do not establish a reliable difference. Figure 4 shows matched changes; the table supplies counts, intervals, tests, and the archival caveat.

## Table 3 — Severity, visibility diagnostic, and failure accounting

**Question/section:** How do success and failure mechanisms change with perturbation magnitude, and what does the privileged visibility diagnostic fail to solve? Robustness and failure analysis.

**Block A rows:** Each of four severities for the normal RGB controller and the corresponding diagnostic visibility fallback. Columns: severity, successes/100 and Wilson interval, total failures, mutually exclusive failure counts, episodes using fallback, fallback calls, and diagnostic-only flag. Normal and fallback successes are both 91/62/31/12; identical marginal totals must not be described as identical full trajectories. Read per-seed outcomes if discussing pairing.

**Exact sources/selectors:** `artifacts/research/robustness_severity_100.json` → `variants["1.0x"…"4.0x"].{severity,successes,total,wilson95,results}`; `artifacts/research/perception_visibility_ceiling_100.json` → the same paths plus `episodes_using_oracle_fallback`, `oracle_fallback_calls`, and `results[].localization_counts`. Failure fields are `results[].failure`; seed linkage is `results[].seed`. Use exhaustive categories: handoff-only, spoon-placement, unreachable grasp, RGB visibility, fork correction exhausted, collision, combined fork-placement plus handoff, and success. Preserve a separate unknown category if any raw string fails the mapping; never silently discard it.

**Verified normal-controller count targets** (rows ordered 1×/2×/3×/4×): handoff-only 7/16/16/9; spoon-placement 2/2/1/0; unreachable 0/12/26/35; visibility 0/4/26/41; fork exhaustion 0/1/0/1; collision 0/3/0/0; combined fork/handoff 0/0/0/2. Together with success these sum to 100 for every severity. Do not count the combined endpoint twice in an exclusive taxonomy.

**Block B (small denominator note or supplement):** Fork tracing: 36 selected severity/seed cases, 28 distinct seeds, 72 handler calls, 36 schedules and 36 already-attempted rejections; source `artifacts/research/fork_recovery_trace.json` → `cases`, `fork_trace[].{episode_id,preclassification,handler_outcome}`. Handoff tracing: 50 selected severity/seed cases, 28 distinct seeds, 39/8/3 retention classifications; source `artifacts/research/handoff_trace.json` → `results[].{seed,severity,classification}`. These are selected diagnostics, not new independent success trials. Detailed readiness and dwell counts remain in Figure 5 and the evidence matrix rather than inflating this table.

**Takeaway/nonduplication:** Figure 4 shows the degradation landscape; the table provides complete denominators and reconciled counts. Privileged fallback is a visibility diagnostic intervention, not a deployable policy, a proven global performance upper bound, or evidence that visual uncertainty never matters.

## Table 4 — Corrected five-seed VLA reproducibility and fresh holdout

**Question/section:** What was reproduced, on how many independent trajectories, and how much does performance vary across trained models? Learned component evaluation.

**Block A rows:** Corrected previously inspected test split; fresh trajectory holdout. Columns: planned/represented source trajectories, unique images, correlated frame-command examples, model seeds, image/trajectory disjointness and contamination status. The corrected inspected test has four represented test trajectories and 1,665 frame-command examples; fresh collection planned 25 and represents 24 trajectories, 3,360 unique images, 10,080 frame-command examples. Seed 8024's failed source episode yields no classifier examples; retain it in the collection accounting. Five models are 42/123/2026/3407/7777, not five new test populations.

**Block B rows:** Each model plus a clearly labeled across-model mean ± sample SD. Columns: accuracy, macro recall, macro F1, matching-command accuracy, blocked-command accuracy, paired instruction-switch accuracy, normal-full-task image accuracy, different-phase-image accuracy, and their descriptive causal drop. To keep the main table readable, move full intervention columns to the supplement and retain three classifier metrics plus one intervention pair in the main table. Do not remove the modality evidence from the paper entirely.

**Exact sources/selectors:** `artifacts/research/vla_five_seed_reproducibility.json` → `per_seed[].seed`, `per_seed[].test.frame_command_metrics.{accuracy,macro_recall,macro_f1}`, `per_seed[].causal`, `across_model_seed`, `frame_command_test_examples`, `independent_represented_test_trajectories`, `test_split_previously_inspected`. All five corrected inspected-split accuracy/recall/F1 scores are 1.0, but this is not untouched confirmatory evidence. `artifacts/research/vla_fresh_holdout_five_seed.json` → `per_model_seed[].{training_seed,frame_command_metrics,causal}`, `model_seed_variation`, `trajectory_variation`, `planned_source_trajectories`, `represented_holdout_trajectories`, `fresh_unique_images`, `fresh_frame_command_examples`, `source_outcomes`. Fresh across-model means ± sample SD, expressed in percent/percentage points, are accuracy **97.333333 ± 0.012935**, macro recall **96.333079 ± 0.011560**, macro F1 **96.925627 ± 0.012458**. The model-mean trajectory accuracy distribution has 24 units and is a different summary; do not substitute its SD for model SD.

**Provenance footnotes:** `artifacts/research/vla_split_audit.json`, `artifacts/research/vla_fresh_holdout_audit.json`, `eval/research/vla_reproducibility_five_seed_protocol.yaml`, `eval/research/vla_fresh_holdout_protocol.yaml`, and `docs/research/vla-reproducibility-audit.md`. Legacy contaminated checkpoint results are excluded from corrected-model rows. Current artifact tracking includes all 3,360 fresh JPEGs; do not repeat the superseded Phase-3A untracked-image warning. Report zero all-example-perfect fresh trajectories for all five models from `trajectory_variation.perfect_for_all_five_models`, not “97% successful robot tasks.”

**Takeaway/nonduplication:** Figure 6 shows the model×trajectory structure; Table 4 fixes exact per-model metrics, denominator hierarchy, and the inspected-versus-fresh distinction. Frame-level binomial significance tests and pooled five-model confidence intervals are inappropriate.

## Table 5 — Clean and targeted-contrast closed-loop paired results

**Question/section:** What exact matched evidence supports clean compatibility and the targeted contrast boundary? Closed-loop integration and robustness.

**Block A: Phase 4.** Rows: ungated, structural callback control, and five VLA checkpoints. Columns: successes/50, Wilson 95% interval, gate rejections, physical-evaluator failures, eligible/completed-progress/rejected gate counts, and denominator. Every variant is 47/50 (94%; Wilson 83.783–97.939%); each learned model has 100/200/0 decisions, not 300 independent task successes. A separate matched-comparison subblock may compactly state all ten VLA-versus-control comparisons share `(both=47, control-only=0, VLA-only=0, neither=3)`, effect 0 pp, raw p=1, Holm p=1; name all ten comparisons or explicitly state the five-by-two family. No equivalence or noninferiority claim.

**Block B: Phase 5.** Separate seed block and a single preselected checkpoint 2026: ungated/clean/moderate are each 29/30 (96.667%; Wilson 83.330–99.409%), strong is 0/30 (0%; Wilson 0–11.351%). Moderate versus clean matched counts `(both=29, clean-only=0, corrupted-only=0, neither=1)`, effect 0 pp, raw/Holm p=1. Strong versus clean counts `(0,29,0,1)`, effect −96.667 pp, raw p=3.7252902985e−9, Holm p=7.4505805969e−9. Multiplicity applies only to the two registered contrast-versus-clean comparisons; baseline versus clean is a separate descriptive structural diagnostic. Strong has 30 gate rejections but **29 additional full-task failures**, because seed 9111 already failed physically under clean.

**Exact sources/selectors:** `artifacts/research/vla_closed_loop_50_analysis.json` and `artifacts/research/vla_closed_loop_contrast_analysis.json` → `variants[variant].{episodes,full_task_successes,full_task_success_rate,full_task_wilson95,gate_rejection_episodes,failure_taxonomy,decisions}`, `paired_comparisons`, `independent_environment_seeds`, `statistics`, `direct_object_write_audit`. Phase-4 pair fields: `transition_counts`, `effect_percentage_points_VLA_minus_control`, `exact_two_sided_mcnemar_p`, `Holm_adjusted_p_across_ten_VLA_vs_control_tests`. Phase-5 fields: `transition_counts`, `effect_percentage_points_corrupted_minus_clean`, `exact_two_sided_mcnemar_p`, `Holm_adjusted_p_across_two_primary_comparisons`. Denominators are 50 and 30 independent matched environment seeds, not 350 and 120 episodes pooled across variants.

**Audit/timing footnotes:** Phase-4/5 direct-write checks are 1,451,030/434,595 with zero detected violations; these checks are correlated integrity observations, not independent safety trials. Phase-5 `isolation` retains all matched controller-render prefixes and common pre-transform gate-boundary checks. If a small latency column is retained, source `variants[variant].decisions.inference_latency_ms.{n,mean,p50,p95,maximum}` and quote `latency_scope`: synchronized actual prediction calls include runtime preprocessing and first calls, exclude model loading/rendering, and in Phase 5 exclude contrast transformation measured separately by `image_transform_wall_ms`. Input copying/preprocessing inside the prediction call stays in prediction timing. Do not conflate this with the preprocessed Intel benchmark or claim end-to-end speedup. Strong stops early, so duration and recovery counts are truncated outcomes, not efficiency gains.

**Takeaway/nonduplication:** Figure 8 shows shared seed outcomes and gate routes; Figure 9 localizes the contrast failure. Table 5 supplies exact paired tests and keeps clean physical failures separate from pre-handoff gate rejection. One-model contrast evidence must not be described as five-model closed-loop OOD robustness.

## Table 6 — Historical Intel/OpenVINO component-deployment evidence

**Question/section:** Was an exported legacy classifier executable on the available Intel devices, and what was its measured isolated inference latency? Deployment feasibility; move to supplement first if space is limited.

**Rows/columns:** CPU, integrated GPU, NPU; full device name; execution device; requested inference precision hint; compile seconds; warmup/timed calls; mean/p50/p95 milliseconds. The source records 30 warmups and 300 timed calls per device. Verified p50/p95 values in milliseconds: CPU **7.354000/11.468480**, iGPU **0.963650/1.314270**, NPU **2.078500/2.900525**. Precision hints are float32/float16/float16. Do not imply those hints establish every operation's effective precision.

**Exact source/selectors:** `docs/evidence/intel/intel_vla_openvino_benchmark.json` → `platform`, `openvino_version`, `model_xml_sha256`, `model_bin_sha256`, `results[]` filtered by `device_requested` and fields `full_device_name`, `execution_devices`, `inference_precision_hint`, `performance_hint`, `compile_seconds`, `warmup_iterations`, `benchmark_iterations`, `latency_mean_ms`, `latency_p50_ms`, `latency_p95_ms`. Measurement scope from the committed `scripts/benchmark_vla_intel.py`: repeated inference on the preprocessed first sample after warmup, not full camera/tokenizer/control-loop latency. Use this actual source script, not the untracked similarly named `scripts/benchmark_vla_openvino.py`.

**Mandatory qualification:** These IR artifacts belong to legacy `vla_planner_v1`, whose global counts were contaminated, not the corrected five-checkpoint evaluation. The JSON's `held_out_accuracy=1.0` concerns 50 deterministically selected samples and is **not clean holdout generalization evidence**; omit an accuracy-performance column or mark it explicitly as a historical execution sanity check. No real-robot experiment, corrected-five-model Intel export validation, sustained robotics throughput, or end-to-end speedup is established. An FPS reciprocal is not a measured robot task rate.

**Takeaway/nonduplication:** This is historical component-deployment feasibility with disclosed timing scope, not another VLA accuracy result. Keep it visually and narratively separate from Tables 4–5.

## Final extraction checklist

Before publication generation, verify every selected artifact against the frozen provenance chain, preserve each original denominator and matched seed join, and attach the category mapping/extraction script to the new figure/table outputs. Resolve the Table-2 archival gap before treating its local raw files as reproducible committed evidence. If a requested precision, metric, or uncertainty field is absent, mark it unavailable; do not fill it using a new experiment or an invented estimate. Keep the failed ACT learned-policy baseline in the limitations/evidence record rather than inventing a controlled comparison table for it.
