# Recovery, robustness, and handoff evidence audit (paper topics A–H)

## Scope and evidence status

Synthesis at research HEAD `c8e921a`, 2026-09-29. This document uses saved results, source inspection, Git history, and arithmetic on existing logs only. No simulator, controller, policy, training, experiment runner, or analysis runner was executed. No previous result or implementation was changed.

The principal distinction is **committed evidence versus locally retained evidence**. The important 100-seed recovery and candidate-ablation JSONs exist and their per-seed records are internally consistent, but they are not tracked at this HEAD and `git log --all -- <path>` finds no retained commit for them. This synthesis does not silently promote them to archived evidence. The Phase-6 restriction permits documents only: archival of these originals would require a separate authorized preservation step, not a rerun.

| Evidence | Exact source | Status at audited HEAD |
| --- | --- | --- |
| 100-seed adaptive baseline | `artifacts/research/baseline_100.json` and CSV | Local-only; not in retained Git history |
| 100-seed recovery comparison | `artifacts/research/recovery_comparison_100.json` and CSV | Local-only; not in retained Git history |
| Candidate registry ablation | `artifacts/research/recovery_candidate_ablation_100.json` | Local-only; not in retained Git history |
| Perturbation severity | `artifacts/research/robustness_severity_100.json` | Committed, `1faf922` |
| Visibility-only oracle fallback | `artifacts/research/perception_visibility_ceiling_100.json` | Committed, `677a81e` |
| Earlier unconditional pose substitution | `artifacts/research/perception_ceiling_100.json` | Local-only; diagnostic, not a valid performance ceiling |
| Fork mechanism trace | `artifacts/research/fork_recovery_trace.json` | Committed, `7157260` |
| Fork orientation/timeout development | `artifacts/research/fork_recovery_dev_10.json` | Committed, `ded780c` |
| Handoff mechanism trace | `artifacts/research/handoff_trace.json` | Committed, `8168ed0` |
| Readiness feature development | `artifacts/research/handoff_proprioception_dev_2x.json` | Committed, `821d4bb` |
| Frozen readiness threshold/seeds | `eval/research/handoff_readiness_threshold.yaml`; `eval/research/handoff_readiness_confirm_100.yaml` | Committed before confirmation, `45b8baf` |
| Readiness confirmation | `artifacts/research/handoff_readiness_confirm_100.json`; `handoff_readiness_confirm_summary.json` in the same directory | Committed, `1717d0c` |
| Readiness-gated regrasp development | `artifacts/research/handoff_gate_dev_20.json` | Committed, `88ab32f` |
| Stabilization-dwell development | `artifacts/research/handoff_stability_dwell_dev_20.json`; corresponding `_analysis.json` | Committed, `eaeb989`; original locally retained record predates that commit |
| Dwell confirmation | `artifacts/research/handoff_dwell_confirm_100.json`; corresponding `_analysis.json` | Committed, `e37f0c9`; protocol `50f9cec`, runner `1a6b54b`, analysis `dea1c89` |
| Earlier ten-seed recovery | `artifacts/evaluations/recovery_matched_seeds.json` | Local-only raw result; committed narrative in `docs/adaptive-recovery.md` and `docs/implementation-status.md` |
| Earlier family-stress matrix | `docs/evidence/full-task-stress-7000-summary.json` | Committed summary; detailed `artifacts/robustness/context-fork-final-7000/` records are local-only |

Relevant committed code includes `scripts/evaluate_full_task.py`, `evaluate_recovery_comparison.py`, `research_recovery_candidate_ablation.py`, `research_robustness_severity.py`, `research_perception_visibility_ceiling.py`, `research_fork_recovery_trace.py`, `research_fork_dual_orientation.py`, `research_handoff_trace.py`, `research_handoff_proprioception.py`, `research_handoff_readiness_gate.py`, `research_handoff_stability_dwell.py`, `analyze_handoff_stability_dwell.py`, `run_handoff_dwell_confirmation.py`, and `analyze_handoff_dwell_confirmation.py`. Production boundaries are defined in `src/mise/full_task.py`, `src/mise/supervisor.py`, `src/mise/recovery_memory.py`, and the independent evaluator. The six unrelated untracked files, including `scripts/research_perception_ceiling.py`, were not opened or changed for this audit.

## Statistical conventions and provenance limits

The independent experimental unit is the environment seed, with conditions or policies paired on that seed. Decisions, camera frames, joint samples, repeated severity conditions, replayed episodes, and recovery attempts are not additional independent units. A selected diagnostic failure set is not an unbiased estimate of population failure frequency.

Unless stated as an existing saved analysis, paired statistics below were **newly calculated from saved logs for this synthesis**, not preregistered tests. Tuple order is `(both succeed, first only, second only, both fail)`. Exact two-sided McNemar uses `min(1, 2 × Binomial(n_discordant, 0.5) lower-tail probability)` and returns 1 with no discordance. Rate intervals are Wilson 95%, `z = 1.959963984540054`; they are intervals for individual rates, not paired effect intervals.

The first journal protocol/script commit `c026d68` is dated 2026-09-18 20:15:36 UTC. Saved creation times for baseline, recovery comparison, candidate ablation, and severity study are respectively 16:16, 18:40, 18:46, and 19:53 UTC that day. Thus retained Git history does not establish a pre-outcome commit/push freeze for these initial studies. Files might have existed beforehand, but that is not equivalent to archived prospective preregistration. Treat A–D as matched/exploratory evidence, not retrospectively preregistered confirmation.

## A. Bounded adaptive recovery benefit

Sources: `artifacts/research/recovery_comparison_100.json`, `.seeds`, `.variants.{none,blind_retry,adaptive}.results[]`, and each variant's `successes`, `total`, `wilson95`, `recovery_attempts`. Seed protocol: `eval/research/baseline_100.yaml`, 2001–2100. Outcome fields are `seed`, `success`, `failure`, `completed_steps`, `direct_object_write`, `randomization`, and the independent `evaluation` snapshot.

| Variant | Independent full-task successes | Wilson 95% | Total recovery attempts |
| --- | ---: | ---: | ---: |
| No recovery | 15/100 | 9.31–23.28% | 0 |
| Bounded blind retry | 15/100 | 9.31–23.28% | 84 |
| Monitored cost-selected recovery | 96/100 | 90.16–98.43% | 94 |

Blind retry versus monitored recovery: `(15, 0, 81, 4)`, +81 percentage points, exact p = `8.271806125530277e-25`. No recovery versus monitored recovery has the same table. No recovery versus blind retry is `(15, 0, 0, 85)`, p = 1. Scene randomization objects match across the three variants for all 100 seeds. No row reports a direct object-state write. `baseline_100.json` has the same adaptive per-seed results after ignoring wall time and the comparison-only variant label; it is corroboration/repetition, not 100 additional independent successes.

The disabled and blind variants each have 84 spoon-outside-goal failures plus one independent spoon-placement failure. Adaptive has three independent physical-handoff failures and one spoon-placement failure. Thus this very large local effect is tied to naturally occurring spoon placement failures in this fixed controller/seed population, not arbitrary failures.

Implementation qualification: `evaluate_full_task.evaluate` passes `memory_write=False` and no `recovery_memory`. `FullTaskController` therefore uses `RecoverySupervisor`, not the memory-backed `AdaptiveRecoverySupervisor`. This demonstrates state-conditioned, bounded, cost-selected correction from registered candidates, **not** an experimentally measured benefit of cross-episode learning or memory updates. `docs/adaptive-recovery.md` documents memory functionality separately; its existence and tests do not turn this comparison into a learned-memory ablation.

Earlier local `artifacts/evaluations/recovery_matched_seeds.json` uses seeds 1001–1010: none/blind 9/10 (Wilson 59.58–98.21%), adaptive 10/10 (72.25–100%). The paired comparison is `(9, 0, 1, 0)`, p = 1; only one naturally occurring failure was rescued. Its controller SHA starts `2a4fcd5d`, whereas the 100-seed study records `cd15a818`. Do not pool them or present the difference in observed baseline rates as a contradiction. Likewise the later local `full_task_post_recovery_optimization.json` is 10/10 with another controller SHA, `b7440c64`.

**Allowed:** “On the retained matched 100-seed simulation block, bounded monitored recovery rescued 81 failures relative to blind retry.” Qualify local-only archival status until resolved. **Overclaim:** “Learned recovery memory generalizes broadly,” “adaptive recovery is a learned motor policy,” or treating the old ten-seed comparison as statistically established superiority. The 96% / +81-point headline should not enter an abstract as fully archived evidence while its raw source remains local-only.

## B. Recovery candidate registry ablations

Source: `artifacts/research/recovery_candidate_ablation_100.json`, `.variants.{direct_only,cautious_only}.results[]`; compare by `seed` with adaptive results above. Both use seeds 2001–2100 and the unchanged independent evaluator. Code: `scripts/research_recovery_candidate_ablation.py`, `VARIANTS`, `DIRECT`, `CAUTIOUS`, `evaluate`.

| Registry | Successes / 100 | Wilson 95% | Recovery attempts |
| --- | ---: | ---: | ---: |
| Direct only | 86 | 77.86–91.47% | 84 |
| Cautious only | 93 | 86.25–96.57% | 84 |
| Default adaptive registry | 96 | 90.16–98.43% | 94 |

| Matched first → second | Transition tuple | Difference | Exact p, exploratory |
| --- | --- | ---: | ---: |
| Direct → default adaptive | `(86, 0, 10, 4)` | +10 points | 0.001953125 |
| Cautious → default adaptive | `(93, 0, 3, 4)` | +3 points | 0.25 |
| Direct → cautious | `(85, 1, 8, 6)` | +7 points | 0.0390625 |

The direct-only arm has ten supervisor-stop failures plus three handoff and one spoon-placement failure; cautious-only has two supervisor stops, one fork-visibility failure, three handoff failures, and one spoon-placement failure. All direct-write flags are false.

Important design nuance: passing `(DIRECT,)` or `(CAUTIOUS,)` replaces the **whole** default registry. The default also contains `arm_A_oriented_fork_regrasp`. These are complete registry restrictions, not a pure comparison of two spoon-ranking algorithms with every other candidate held constant. The saved ablation rows do not include the full action/physics trace hashes available in later studies. Do not infer an isolated causal benefit of ranking or memory from these endpoints.

No prespecified multiplicity family was found. As an explicitly post hoc sensitivity calculation, Holm over these three comparisons gives 0.005859375, 0.25, and 0.078125 respectively. In particular, the raw direct-versus-cautious p = 0.0391 is not a defensible unqualified superiority headline.

**Allowed:** “Restricting the registered correction set reduced observed success; the default registry outperformed direct-only on this block.” **Overclaim:** “Optimal candidate selection is proven,” “cautious is significantly superior without qualification,” or “the ablation isolates learned recovery.” These raw results remain local-only.

## C. Perturbation robustness

Committed source: `artifacts/research/robustness_severity_100.json`, `.variants['1.0x'|'2.0x'|'3.0x'|'4.0x'].results[]`; seeds 3001–3100 in `eval/research/robustness_100.yaml`. Code: `research_robustness_severity.create_scaled_env`, `BASE_LIMITS`, `SEVERITIES`, `evaluate`.

Each severity reuses the same deterministic random draws and scales object XY offsets, mass deviation from 1, and friction deviation from 1 **together**. At 1×, plate/mug offsets are bounded by ±6 mm and spoon/fork by ±3 mm, mass by 0.97–1.03, friction by 0.95–1.05. At 4× these become ±24/±12 mm, 0.88–1.12, and 0.80–1.20. Primitive shapes, fiducial colors, task, controller, adaptive recovery, and 7500-control-step budget remain fixed. These data do not separate the causal effects of position, mass, and friction.

| Severity | Full-task success / 100 | Wilson 95% | Total recovery attempts |
| --- | ---: | ---: | ---: |
| 1× | 91 | 83.77–95.19% | 94 |
| 2× | 62 | 52.21–70.90% | 86 |
| 3× | 31 | 22.78–40.63% | 63 |
| 4× | 12 | 7.00–19.81% | 56 |

All 400 direct-write flags are false. There are 100 independent seeds with four repeated conditions, not 400 independent environments. Fewer recovery attempts at high severity do not imply better efficiency: more episodes stop before reaching recoverable stages.

Mutually exclusive terminal failure-string taxonomy, recomputed from `results[].failure` (group all `No reachable downward grasp pose` strings; retain joint fork-placement/handoff separately):

| Terminal outcome | 1× | 2× | 3× | 4× |
| --- | ---: | ---: | ---: | ---: |
| Success | 91 | 62 | 31 | 12 |
| Physical handoff only | 7 | 16 | 16 | 9 |
| Spoon placement | 2 | 2 | 1 | 0 |
| Unreachable grasp | 0 | 12 | 26 | 35 |
| Insufficient utensil RGB visibility | 0 | 4 | 26 | 41 |
| Exhausted fork candidate | 0 | 1 | 0 | 1 |
| Forbidden collision | 0 | 3 | 0 | 0 |
| Joint fork placement and handoff | 0 | 0 | 0 | 2 |

Post hoc matched 1×→2×, 3×, 4× tables are `(58,33,4,5)`, `(29,62,2,7)`, `(12,79,0,9)`, with differences −29, −60, −79 points and exact p-values `1.0843941709026694e-6`, `2.2562247209423347e-16`, `3.308722450212111e-24`. A severity-response plot is more informative than emphasizing these exploratory tests.

The 91/100 nominal result is not inconsistent with 96/100 in A: this is a different seed block. Neither should be silently substituted for the other.

**Allowed:** “Success degraded sharply as a bounded, jointly scaled physical perturbation envelope increased.” **Overclaim:** “Broad robustness/generalization,” “real-world robustness,” independent 400-trial binomial inference, or attributing all degradation to vision.

## D. Visibility diagnostic

Committed source: `artifacts/research/perception_visibility_ceiling_100.json`, matched to C by severity and seed. Additional selectors: `.variants[severity].episodes_using_oracle_fallback`, `.oracle_fallback_calls`, and `results[].localization_counts`.

Normal RGB localization is retained whenever it succeeds. Only the specific insufficient-visibility exception is replaced by exact colored-handle geometry from the simulator. This is privileged diagnostic intervention, not a deployable policy. Code: `research_perception_visibility_ceiling.privileged_utensil_detection` and the temporary `fallback_locator` wrapper.

| Severity | Episodes using fallback / 100 | Fallback calls | Full-task successes / 100 |
| --- | ---: | ---: | ---: |
| 1× | 0 | 0 | 91 |
| 2× | 4 | 4 | 62 |
| 3× | 26 | 37 | 31 |
| 4× | 41 | 60 | 12 |

Every per-seed success outcome matches normal execution: paired success tables `(91,0,0,9)`, `(62,0,0,38)`, `(31,0,0,69)`, `(12,0,0,88)`, p = 1 at each severity. Failure strings change on exactly 0/4/26/41 episodes. Post-fallback unreachable-grasp counts are 0/16/39/55 and fork-candidate exhaustion counts 0/1/13/22; the visibility stops are replaced by later physical/kinematic stops, not task rescues.

**Allowed:** “Removing these visibility-triggered stops did not rescue full-task success on the inspected block and exposed downstream kinematic/recovery limits.” **Overclaim:** “Vision is irrelevant,” “perfect perception cannot help,” equivalence, or normal sensor-only execution of the oracle arm.

Do not confuse this committed study with local `perception_ceiling_100.json`. The earlier record substitutes exact body poses for all utensil localization, reports 0/100 at every severity, and has 95/81/77/79 unreachable-grasp failures. This intervention changes the perception–motor interface even on normally visible scenes. Without a validated preservation/equivalence argument it is not a valid performance upper bound. The unrelated untracked implementation was intentionally not opened; its exact failure cause is not newly diagnosed here. Preserve the negative record and exclude it from a headline “oracle ceiling” claim.

## E. Fork failure mechanism and unsuccessful development candidate

Committed diagnostic `fork_recovery_trace.json` contains **36 selected severity×seed cases, only 28 distinct seeds**: one at 2×, thirteen at 3×, twenty-two at 4×. They are selected from the visibility-fallback diagnostic, not a new unbiased failure sample. Its 72 `.fork_trace[]` handler events divide into 36 `candidate_available` / `recovery_scheduled` events and 36 `fork_candidate_already_attempted` / `recovery_rejected` events. None are classified as timeout, per-skill attempt-budget, or episode-budget filtering. Relevant fields include `preclassification`, `handler_outcome`, `untried_fork_candidates`, `within_step_timeout`, `step_elapsed_s`, and `step_timeout_s`.

This supports exhaustion of the one attempted fork correction in these selected cases. It does not show that budgets never matter elsewhere, that unlimited retries would work, or that candidate diversity is sufficient to solve the physical failure.

The subsequent committed `fork_recovery_dev_10.json` tests seeds 4001–4010 at 3× and 4× with `current_55`, `current_75`, `alternate_55`, and `dual_75`. `research_fork_dual_orientation.VARIANTS` specifies original/π-equivalent wrist orientation and 55/75-second fork timeout. Every variant has the same per-seed success outcomes: 3/10 at 3× and 1/10 at 4×, across 80 condition episodes but ten independent seeds. All comparisons with `current_55` have zero success discordance, exact p = 1. Wilson intervals would be 10.78–60.32% for 3/10 and 1.79–40.42% for 1/10; they are wide. The alternate is explicitly an experimental, unregistered candidate, not an added validated production action.

**Allowed:** “Tracing identified candidate exhaustion; a small orientation/timeout development study did not improve task success.” **Overclaim:** “The fork problem was solved,” “a second candidate is validated,” or equivalence of the alternatives.

## F. Handoff failure mechanism

Source: `artifacts/research/handoff_trace.json`, `.results[]`, especially `classification`, `severity`, `visited_handoff_phases`, `trace`, `held_pattern_frames`, `controller_done`, and `handoff_complete`. `research_handoff_trace.failing_cases` selects C's failed episodes whose terminal string contains `physical_handoff`; `classify` uses the independent evaluator state-machine trajectory.

| Selected failure classification | 1× | 2× | 3× | 4× | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| B never reached retention after A release | 7 | 10 | 14 | 8 | 39 |
| B retention state seen but certification absent | 0 | 6 | 2 | 0 | 8 |
| B never established dual-grasp state | 0 | 0 | 0 | 3 | 3 |
| Selected failures | 7 | 16 | 16 | 11 | 50 |

All 50 traces finish the controller's task sequence while independent handoff certification remains false; direct-write flags are zero. These are 50 selected severity×seed cases but **28 unique seeds**, not 50 independent trials or all handoff failures in every possible sense. The taxonomy uses evaluator transitions: “never retained” does not mean the trace contains no B-only contact at any later time. Later table regrasp can produce B-only contacts without a valid donor-to-receiver retention sequence.

**Allowed:** “In the selected failure traces, receiver retention/certification dominated, exposing why symbolic completion or final object placement alone is insufficient.” **Overclaim:** “78% of all handoffs fail due to receiver retention,” causal certainty from classification, or object placement proving a physical handoff.

## G. Proprioceptive readiness signal and failed regrasp intervention

The feature is the population standard deviation (`np.std`, ddof 0) of actual receiver/B gripper joint position over the final ten original `receiver_grasp` samples, before donor release. The frozen rule is secure if std ≤ `0.003489705660270892`. Robot joints/action history are admissible runtime inputs; simulator contacts and eventual independent handoff certification are offline labels only. The samples within each window are not independent test observations.

Raw selectors: `handoff_proprioception_dev_2x.json` and `handoff_readiness_confirm_100.json`, `.results[].{seed,reached_handoff,handoff_complete,phase_features.receiver_grasp.end_actual_std,samples}`. A positive label is eventual independently certified handoff, not proof that a causal physical state has been fully identified at the measurement instant.

| Study | All / reached episodes | Certified among reached | TP / FP / TN / FN | Sensitivity | Specificity |
| --- | ---: | ---: | --- | ---: | ---: |
| Development, seeds 3001–3100, 2× | 100 / 94 | 70/94 | 58 / 0 / 24 / 12 | 82.86% | 100% |
| Threshold confirmation, seeds 5001–5100, 2× | 100 / 93 | 66/93 | 56 / 0 / 27 / 10 | 84.85% | 100% |

The threshold was selected by maximizing development balanced accuracy (91.43%). Confirmation balanced accuracy is 92.42%. Saved confirmation Wilson intervals are sensitivity 74.31–91.56% (56/66), specificity 87.54–100% (27/27). The predeclared point-estimate requirements—specificity ≥90%, sensitivity ≥60%—pass. The specificity interval's lower bound is **below** 90%; this is not evidence that population specificity exceeds 90% with 95% confidence. No false-secure prediction was observed in 27 negative cases, not proof that false-secure risk is zero.

Feature medians, recomputed from episode-level features: development certified 0.0004837993 versus uncertified 0.0062330741; confirmation certified 0.0005068682 versus uncertified 0.0054128781. Distributions overlap: some certified episodes have std above the threshold. Plot the episode points/distributions, not ten joint frames as ten observations. Full-task successes are 62/100 in development and 61/100 in confirmation; do not conflate the diagnostic's conditional endpoint with task success.

Metadata discrepancy: the confirmation raw JSON retains `development_only: true` and the development collector schema. The separate frozen protocol at `45b8baf`, exact 5001–5100 rows, and saved `handoff_readiness_confirm_summary.json` at `1717d0c` establish its intended frozen-threshold confirmation role. Disclose this inconsistency rather than changing the original artifact or trusting the flag alone. Independently recomputing the confusion matrix reproduces the summary exactly.

Prediction did not automatically deliver a useful intervention. Committed `handoff_gate_dev_20.json`, seeds 6001–6020 at 2×, compares baseline, always regrasp, and gated regrasp: baseline handoff/task 14/20, always regrasp 0/20 with twenty regrasp episodes, gated regrasp 12/20 with eight regrasp/gate-stop episodes. Baseline→always tuple `(0,14,0,6)`, p = 0.0001220703125; baseline→gated `(12,2,0,6)`, p = 0.5. These are exploratory tests; there were no rescued baseline failures. All 20 reached handoff. This negative intervention must not disappear behind the successful diagnostic classification.

**Allowed:** “A frozen pre-release proprioceptive feature predicted subsequent handoff certification on a held-out seed block, conditional on reaching receiver grasp.” **Overclaim:** “Universal grasp-security detection,” real-robot validation, a guaranteed-safe gate, or proven improved handoff control from the feature alone.

## H. Dwell development and failed confirmation

Committed notes: `docs/research/experiment-8c-dwell-development.md` and `experiment-8c-dwell-confirmation.md`. Exact intervention/protocol: `eval/research/handoff_dwell_confirm_protocol.yaml`; one second of closed-gripper hold at executed poses after the original receiver grasp and before donor release. No regrasp, Cartesian repositioning, second readiness test, retuned threshold, or production-controller change. Runtime gating uses only the frozen initial proprioceptive rule.

Development, seeds 6001–6020 at 2×: `handoff_stability_dwell_dev_20.json` and `_analysis.json`. Baseline handoff and task 14/20; always and gated dwell each 17/20. Wilson 95% is 48.10–85.45% versus 63.96–94.76%. Both paired tables are `(14,0,3,3)`, +15 points, exact p = 0.25. Seeds 6004, 6006, 6020 are rescued; none are lost. Always inserts twenty holds, gated eight. The documented historical replay matched sixty episode core outcomes, but replay is not additional independent evidence and was not repeated here.

Confirmation uses the protocol frozen before outcomes, 7001–7100, 300 saved condition episodes, 100 paired seed units. All three variants reach handoff on the same 93 seeds; the remaining seven stay in every 100-seed full-task denominator.

| Variant | Certified handoff / reached | Wilson 95% | Full task / 100 | Wilson 95% | Holds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 68/93 | 63.32–81.08% | 63 | 53.22–71.82% | 0 |
| Always dwell | 72/93 | 67.93–84.73% | 70 | 60.42–78.11% | 93 |
| Gated dwell | 73/93 | 69.10–85.62% | 68 | 58.34–76.33% | 33 |

Primary baseline→gated **handoff** table `(66,2,7,18)`, +5/93 = +5.3763 points, exact p = 0.1796875: the prespecified positive-effect/p<0.05 rule fails. Baseline certifications are lost on 7007 and 7038; seven others are gained. The primary endpoint is not 68/100 versus 73/100 and is not full-task success.

Saved secondary matched tables (first→second):

| Comparison | Handoff tuple / p | Full-task tuple / p |
| --- | --- | --- |
| Baseline → gated | `(66,2,7,18)` / 0.1796875 | `(62,1,6,31)` / 0.125 |
| Baseline → always | `(65,3,7,18)` / 0.34375 | `(61,2,9,28)` / 0.0654296875 |
| Gated → always | `(72,1,0,20)` / 1 | `(67,1,3,29)` / 0.625 |

All six tables and exact p-values were independently recomputed from `.variants[variant].results[]` and match `handoff_dwell_confirm_100_analysis.json` `.paired_comparisons`. The first two columns of the last handoff comparison correctly mean gated-only one, always-only zero. Secondary tests are exploratory, not extra unadjusted superiority claims.

Gating avoids sixty of the ninety-three nominal one-second holds (64.5% fewer interventions), but no equivalence/noninferiority margin was registered. All sixty-seven nonintervened gated episodes, including seven that never reach handoff, match baseline on saved reach/certification/task/failure/recovery/simulation-time fields. Recovery-attempt totals are 78/91/79 for baseline/always/gated. All direct-write flags are zero. Mean total simulated times 124.06/125.95/123.695 seconds are trajectory totals, not dwell latency: later recovery and failure paths differ. Wall-clock differences are descriptive execution measurements, not a rigorous speed comparison.

**Allowed:** “Development suggested benefit, but frozen confirmation did not establish improved handoff certification; the positive point estimate and intervention reduction are retained.” **Overclaim:** “Gated dwell is validated to improve success,” “non-significance proves no benefit,” “same efficacy with fewer holds,” or replacing the failed primary test with the more favorable secondary full-task point estimate. The development +15-point effect and confirmatory +5.38-point effect must not be blended.

## Cross-study seed reuse: qualify ‘fresh’

A read-only typed-seed scan covered 1,161 retained JSON/YAML files under `artifacts`, `data`, `eval`, and `docs/evidence`, excluding source snapshots/model directories and files above 50 MB. Numeric metrics were not treated as seeds. Relevant retained-history JSON/YAML blobs under those roots were also parsed before each freeze. This is a bounded repository/local-record audit, not proof that no undocumented external experiment occurred.

| Block | Prior overlap found | Correct interpretation |
| --- | --- | --- |
| Readiness 5001–5100 | None in retained local typed-seed records beyond its own raw/protocol; zero hits in 22 pre-`45b8baf` JSON/YAML blobs | Held out from inspected development/earlier retained records; not an unlimited global novelty guarantee |
| Regrasp/dwell development 6001–6020 | 6001–6002 in earlier `artifacts/robustness/accepted-heldout-pilot/` and committed `docs/evidence/final-audit-experiments.json`; also found in 26 pre-`88ab32f` blobs | New development block for these interventions, not globally unused seeds |
| Dwell confirmation 7001–7100 | 7001–7010 in prior fifty-case stress matrix and committed `docs/evidence/full-task-stress-7000-summary.json`; found in 30 pre-`50f9cec` blobs | Disjoint from threshold/development blocks, but ten numeric seeds were used earlier under other conditions |

The reused cases are **not identical episodes**. The older 7000 stress snapshot has `full_task.py` SHA-256 `dba9e84851b82d8bf203dfdfbede6a97579610b02f780c150faac639829ecabb`; the 6000 pilot has `32b79df50b64f84af3b30ee692fe16cf2c7665a015a1bf6507f9541d93127754`; the journal production baseline is `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7`. Legacy families alter lighting, background, primitive shape, physical properties, or combinations; dwell uses 2× nominal-envelope position/mass/friction scaling. Report the reuse and distribution/version difference. Do not rewrite “fresh confirmation” as “one hundred never-before-used environment seeds,” and do not retrospectively remove ten outcomes or rerun them.

## Earlier evidence outside the research directory

Locally retained `artifacts/robustness/final-matrix/results.json` reports 18/50; `perception-fix-matrix/results.json` 24/50 (both seeds 1001–1010 across five families); `accepted-heldout-pilot/results.json` 5/10 (6001–6002 across five families); `context-fork-final-7000/results.json` 29/50 (7001–7010 across five families). These are different historical code/distribution stages, not one pooled trial set or a clean isolated intervention sequence.

The committed latest legacy summary preserves lighting 9/10, background 10/10, physical 10/10, shape 0/10, combined 0/10. Ten seeds repeated across five families are not fifty independent seed draws. Shape and combined failures forbid a broad generalization claim. Use this as historical robustness-boundary context, not a substitute for the later severity study or VLA-specific OOD evidence. The detailed local manifests retain source snapshots and per-case scene changes for future authorized archival; this phase does not change them.

## Reproducibility anchors and abstract exclusions

SHA-256 of the local-only principal evidence read in this audit:

| File | SHA-256 |
| --- | --- |
| `artifacts/research/baseline_100.json` | `0d5ffabe72873f3e73603fe1e91e6c2cf9a50999b46b3e9562ad3506603673a8` |
| `artifacts/research/recovery_comparison_100.json` | `0e66ff688f8c448e05e7c2b0c160b70584382a6f11411fb470d186e3e6137630` |
| `artifacts/research/recovery_candidate_ablation_100.json` | `40c3dffcaa857b3997aa24761f69fd5a8aa4c1c53eac5cdca71c224d74085b8a` |
| `artifacts/evaluations/recovery_matched_seeds.json` | `5626da7c41a469d03b8625815a1a8d90aa97043960615bbacc494e790f86b2b1` |

The recovery comparison's recorded controller/evaluator-script/supervisor hashes match the current files. Candidate ablation lacks an equivalent embedded source-hash map, an additional provenance limitation. The committed severity and visibility raw hashes are respectively `98b42fa296adca61a05b9520fcf56835c4add068304f4d9bf7aea5726d7ee396` and `94fd22a66a70a16c2bb0a9c8395b8625a07a1118584ee65f627b69c16b86b7e3`.

Do not put the following in an abstract as unqualified positive findings: local-only 96% / +81-point recovery evidence; post hoc candidate p = 0.0391; development dwell +15 points; a confirmed dwell improvement; 100% specificity without its 27-negative denominator and interval; selected-trace mechanism percentages as population rates; “perfect perception ceiling” from the failed unconditional substitution; or globally fresh 7001–7100 seeds. The strongest honest A–H story is bounded monitored correction with explicit provenance qualifications, a sharply measured perturbation boundary, mechanistic diagnostics that informed but did not guarantee successful intervention, and a transparently failed frozen dwell confirmation.
