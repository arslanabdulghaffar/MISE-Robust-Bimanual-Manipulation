# Paper statistical audit — Phase 6

Cutoff: `c8e921a`. Saved data only; no simulation, training, model inference, changed result, or new confirmatory experiment. Read-only recomputation of counts, Wilson intervals and exact paired tests is verification, not retrospective preregistration. Detailed source selectors/checks are in the [recovery audit](paper-recovery-evidence-audit.md), [VLA audit](paper-vla-evidence-audit.md), and [matrix](paper-evidence-matrix.md).

## 1. Units, dependence and denominators

| Evidence | Correct denominator and unit | Dependence / forbidden aggregation |
| --- | --- | --- |
| A recovery strategy comparison | 100 environment seeds per mode; three matched modes, not 300 independent environments | Same scene randomization across modes; local-only raw evidence. Historical ten-seed comparison is another controller revision and must not be pooled. |
| B candidate registries | 100 matched environments; direct-only 86, cautious-only 93, default adaptive 96 successes | Registry restriction also removes the default fork candidate. This is not a pure test of the ranking rule; same baseline reused, no extra 100 independent controls. |
| C physical severity | 100 base seeds per severity, 400 runs over four severities | Shared seed block; summarize per severity, not as 400 independent environment draws. Scalar severity jointly changes scene parameters, not one isolated physical factor. |
| D visibility diagnostic | Same 100 base seeds at each of four severities | Diagnostic privileged fallback, not deployable policy; selected fallback counts and unchanged success are not an equivalence test. |
| E fork traces | 36 selected severity×seed cases, 28 unique seeds; 72 recorded handler calls | Cases selected for failure and seeds repeated across severity; calls are not independent task trials. Development orientation variants use ten seeds per severity. |
| F handoff traces | 50 selected severity×seed failures, 28 unique seeds | Mechanism categories describe this selected failure subset, not a population handoff failure rate. |
| G readiness development | 100 attempted, 94 reached handoff, 70 certified / 24 failed | Threshold chosen on these outcomes; do not report fitted development sensitivity/specificity as held-out. |
| G readiness confirmation | 100 attempted, 93 reached; sensitivity 56/66, specificity 27/27 | Seven unreached episodes do not enter the classifier denominator. Only 27 negative cases support specificity. |
| H dwell development | 20 matched seeds, all reached; three policies | Same development population used to motivate confirmation. |
| H dwell confirmation | 100 matched environments for full-task endpoint; same 93 reached for conditional handoff | Keep seven unreached failures in full-task denominator. Conditional handoff and full-task success are different endpoints. |
| I/J original VLA | 20 train, 5 validation, **4** represented test source trajectories; 1,665 test records / 555 images | Three command variants share an image; adjacent images share a trajectory. Missing failed source 62001 is not a fifth represented test trajectory. |
| J training sensitivity | Five fitted models on the same fixed data | Report mean and sample SD across five model seeds. It does not increase the number of test trajectories or quantify environment sampling uncertainty. |
| K fresh holdout | 25 source attempts, 24 successful represented trajectories, 3,360 images, 10,080 records per model | Failed source 8024 remains in source-collection accounting but has no VLA examples. Five models × 24 is not 120 independent trajectories. |
| L offline OOD | Same 24 trajectories, 24 new conditions × five models, reused clean baseline | 1,209,600 predictions are repeated model/condition/frame/command observations, not independent trials; no frame-binomial significance test. |
| M clean closed loop | 50 matched environments × seven variants = 350 episodes; 50 per variant | Five learned models share all environments. Do not use 250 as the independent environment denominator or 1,500 decisions as task trials. |
| N contrast closed loop | 30 matched environments × four variants = 120 episodes; **one** model | Clean, moderate and strong share seeds; neither 90 nor 120 is the independent environment count. Decisions after strong rejection are unobserved, not successful. |
| O Intel | One historical model, one machine, three devices; 50 deterministic records per device, 300 timed calls after 30 warmups | Timed repetitions use the first preprocessed sample. No across-machine CI; sample accuracy is contaminated-prototype evidence, not corrected held-out performance. |
| P full-task ACT | Two local development variants, each one smoke on seed 63000 | Two failed attempts are not two independent environment seeds or a statistical policy comparison. Separate mug-only 2/10, 1/5, 0/5 and 10/10 studies have different models/populations. |

## 2. Interval and matched-test conventions

For a binomial rate `p = k/n`, the two-sided Wilson 95% interval uses `z = 1.959963984540054`, denominator `1 + z²/n`, center `(p + z²/(2n))/(1 + z²/n)`, and half-width `z sqrt(p(1-p)/n + z²/(4n²))/(1 + z²/n)`. Zero observed failures does not mean zero population risk. A per-condition Wilson interval is not an interval for the paired difference.

For a matched binary comparison let `b` be reference-only successes and `c` candidate-only successes. Exact two-sided McNemar is `min(1, 2 × BinomialCDF(min(b,c); b+c, 0.5))`, with p = 1 when b+c = 0. Effect is **candidate minus reference** in percentage points. Do not substitute an unpaired proportion test, interpret p as an effect size, or infer equivalence from p = 1.

Holm adjustment sorts the prespecified family p-values, multiplies each ordered value by its remaining family size, applies a cumulative maximum and caps at one. Phase 4 uses ten comparisons (five models versus each of two controls); Phase 5 uses two contrast-versus-clean comparisons. Baseline/structural or baseline/clean diagnostics are outside those respective families. Earlier recovery/candidate post-hoc p-values have **no prospectively frozen Holm family** and must not acquire a confirmatory label.

## 3. Checked numerical results

### Recovery and candidate comparisons: exploratory, local-only

The rechecked paired tuple order is `(both succeed, reference only, candidate only, both fail)`.

| Comparison | Tuple | Difference | Exact p | Interpretation |
| --- | --- | ---: | ---: | --- |
| Blind retry → adaptive | (15, 0, 81, 4) | +81 pp | 8.2718061×10⁻²⁵ | Large observed matched effect in this bounded saved block; no global/general recovery claim. |
| Direct-only → default adaptive | (86, 0, 10, 4) | +10 pp | 0.001953125 | Registry comparison, exploratory. |
| Cautious-only → default adaptive | (93, 0, 3, 4) | +3 pp | 0.25 | No established superiority; not equivalence. |
| Direct-only → cautious-only | (85, 1, 8, 6) | +7 pp | 0.0390625 | Unadjusted post-hoc result, not a multiplicity-controlled discovery. |

Per-mode counts are none 15/100, blind 15/100, adaptive 96/100. Git commit `c026d68` is later than these result timestamps and the initial robustness collection; Git does not establish pre-outcome preregistration for A–C. Prior retained ten-seed results were 9/10 versus 10/10 (one discordance; exact p = 1), not an independent replication of the larger effect under an identical implementation.

### Readiness and dwell: keep prediction separate from intervention

Readiness confirmation has TP 56, FP 0, TN 27, FN 10: sensitivity **84.848%**, Wilson **74.307–91.556%**; specificity **100%**, Wilson **87.544–100%**; balanced accuracy **92.424%**. Frozen point-estimate requirements (specificity ≥90%, sensitivity ≥60%) pass. The specificity lower confidence limit is below 90%; do not claim the population specificity was established to exceed 90%. Its raw collector's `development_only:true` label is stale; the separate threshold/seed protocol and summary establish the confirmatory role. Do not edit historical data to repair that label.

Dwell development: baseline 14/20; always and gated 17/20, each +15 pp and exact p = 0.25. Gated uses 8 rather than 20 holds. It motivated a new comparison but did not establish efficacy.

| Dwell confirmation endpoint | Baseline | Always | Gated | Primary/secondary status |
| --- | ---: | ---: | ---: | --- |
| Certified handoff among reached | 68/93 | 72/93 | 73/93 | Baseline→gated primary: (66,2,7,18), +5.376 pp, p = 0.1796875; **confirmation criterion not met**. |
| Full-task success | 63/100 | 70/100 | 68/100 | Baseline→gated secondary: (62,1,6,31), +5 pp, p = 0.125. |
| Inserted one-second holds | 0 | 93 | 33 | Count reduction, not equivalence of efficacy or measured total latency saving. |

Baseline→always handoff p = 0.34375; full-task p = 0.0654296875. Gated versus always handoff p = 1; full-task p = 0.625. Secondary tests are exploratory. Do not replace the unsuccessful primary endpoint with whichever secondary estimate looks strongest. Zero/missing reach mismatches were checked: the same 93 reached in every arm.

### Offline VLA: cluster-aware interpretation

Corrected five-model fixed-test accuracy/macro recall/macro F1 each equal 100% ± 0 model SD, but the known test contains only four trajectories. Fresh accuracy is **97.333% ± 0.013 pp model SD**, not a 95% CI. Across 24 trajectories, the five-model-mean accuracy ranges **96.860–97.749%**, trajectory SD **0.285 pp**. Each model has **0/24 perfectly classified trajectories**, Wilson **0–13.80%**. This is a trajectory-perfect endpoint, not task success.

Offline strong contrast is **60.306% ± 12.502 pp model SD** across five models; model 2026 alone is **80.377%**. Phase 5 uses that prespecified model, so neither the five-model mean nor the most fragile model may be substituted for its baseline. Saved per-condition predictions reproduce the confusion matrices and summary metrics. Clean per-record predictions were not retained in Phase 3A; do not fabricate clean→corrupted individual error transitions or call OOD examples individually newly induced errors. Aggregate/per-trajectory comparisons remain available.

### Matched closed-loop results

| Study/variant | Rate | Wilson 95% | Matched comparison |
| --- | ---: | --- | --- |
| Phase 4, each of seven variants | 47/50 = 94% | 83.783–97.939% | Each learned-control pair (47,0,0,3); Δ0 pp; raw and Holm p = 1. |
| Phase 5 ungated, clean, moderate, separately | 29/30 = 96.667% | 83.330–99.409% | Clean→moderate: (29,0,0,1), contrast-minus-clean Δ0 pp, p = 1. |
| Phase 5 strong | 0/30 = 0% | 0–11.351% | Clean→strong (0,29,0,1); Δ−96.667 pp; raw p = 3.7252903×10⁻⁹, Holm p = 7.4505806×10⁻⁹. |

Phase 4 has no gate rejects among 50 episodes per model; the 0/50 Wilson upper bound is approximately **7.135%**, not zero risk. Strong Phase-5 rejection is 30/30 episodes but 30/120 decisions (25%): these denominators answer different questions. Strong causes 29 additional task failures, not 30, because seed 9111 already fails physically under clean. All physical failure labels are retained rather than counted as gate errors.

## 4. Timing audit

- Phase-4/5 CUDA prediction latency includes runtime preprocessing and actual first calls, excludes camera rendering and shared model loading; Phase 5 also excludes separately measured contrast/image preparation. Actual first calls of 345.993 ms (Phase 4) and 347.095 ms (Phase 5) remain included. Fixed execution order and different reached-boundary populations confound model/condition timing comparisons.
- Historical Intel timing measures repeated compiled-model calls on prepared inputs, excluding image acquisition and preprocessing; it is not comparable without qualification to CUDA gate latency. Precision fields are resolved hints, not proof of every operator's precision.
- Dwell nominal inserted seconds, simulation duration, wall duration and successful-task completion speed are different variables. Early gate failure and changed downstream recovery can shorten runtime without improving efficiency.
- Do not construct confidence intervals from repeated timing calls as if they were independent machines or deployments. Report descriptive mean/p50/p95 and the exact scope.

## 5. Seed/provenance corrections

- Dwell seeds 7001–7010 overlap a historical 50-case stress study; development 6001–6002 overlap a historical stress pilot. Those older studies used different controller hashes and perturbation distributions. “New to the dwell protocol” is defensible; “never previously used anywhere” is not. Do not pool old and new episodes.
- Readiness 5001–5100 has no earlier typed seed use in the audited retained historical JSON/YAML evidence; as with later seed audits, undocumented external use cannot be excluded.
- Fresh VLA images are committed: **3,360 JPEGs** at `data/vla_planner_fresh_holdout_v1/images/`. The Phase-3A note's contrary statement was corrected by Phase 3B. Large raw source `.npz` files remain local. Five corrected checkpoint files are committed.
- All 470 Phase-4/5 per-episode records and their aggregates are committed at the cutoff. Local recovery/ablation and full-table ACT records are not made durable merely by appearing in this audit.

## 6. Abstract exclusion / inclusion gate

**Do not place these as positive headline numbers in the abstract:** historical prototype 100% accuracy; five-model 100% fixed-test accuracy without the four-known-trajectory qualification; 96/100 recovery until local raw records are archived; +15 pp dwell development; +5.38 pp dwell confirmation as a proven improvement; 100% specificity without n = 27 negatives; 64.5% fewer holds as equivalent efficacy or faster tasks; any selected-failure mechanism percentage as a population rate; 0.964 ms as full-system latency; 50/50 sampled Intel accuracy as clean generalization; either ACT smoke as comparative superiority; 250/350/120 pooled denominators as independent environments; 0/30 strong as a five-model result.

**Suitable bounded anchors:** 97.333% mean fresh record accuracy across five models on 24 represented trajectories (state success conditioning); 47/50 success for each clean variant on the same 50 environments (observed compatibility, not equivalence); 29/30 clean versus 0/30 strong gate-input contrast on 30 matched environments for model 2026. Include only as many numbers as the abstract can qualify honestly. The paper must retain failed confirmation and physical failure analysis even if not all are in the abstract.
