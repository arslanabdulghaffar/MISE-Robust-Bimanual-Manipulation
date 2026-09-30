# Supplementary Table S3. Complete severity and failure accounting

Four jointly scaled physical-scene perturbation severities and a paired privileged-visibility diagnostic, each with 100 episodes on the same seeds 3001–3100. Integer failure columns count episodes; marginal intervals are Wilson 95%. Reusing seeds across severities does not create 400 independent environments. Selected fork/handoff trace counts below use separate failure-conditioned denominators.

## Normal RGB controller

| Severity | Successes / 100 | Wilson 95% (%) | Fallback episodes / calls |
| --- | --- | --- | --- |
| 1× | 91 | 83.774–95.193 | 0 / 0 |
| 2× | 62 | 52.210–70.902 | 0 / 0 |
| 3× | 31 | 22.780–40.626 | 0 / 0 |
| 4× | 12 | 6.999–19.812 | 0 / 0 |

| Exclusive outcome count | 1× | 2× | 3× | 4× |
| --- | --- | --- | --- | --- |
| Success | 91 | 62 | 31 | 12 |
| Handoff only | 7 | 16 | 16 | 9 |
| Spoon placement | 2 | 2 | 1 | 0 |
| Unreachable grasp | 0 | 12 | 26 | 35 |
| RGB visibility | 0 | 4 | 26 | 41 |
| Fork correction exhausted | 0 | 1 | 0 | 1 |
| Collision | 0 | 3 | 0 | 0 |
| Fork placement + handoff | 0 | 0 | 0 | 2 |
| Unknown | 0 | 0 | 0 | 0 |

## Privileged visibility fallback

| Severity | Successes / 100 | Wilson 95% (%) | Fallback episodes / calls |
| --- | --- | --- | --- |
| 1× | 91 | 83.774–95.193 | 0 / 0 |
| 2× | 62 | 52.210–70.902 | 4 / 4 |
| 3× | 31 | 22.780–40.626 | 26 / 37 |
| 4× | 12 | 6.999–19.812 | 41 / 60 |

| Exclusive outcome count | 1× | 2× | 3× | 4× |
| --- | --- | --- | --- | --- |
| Success | 91 | 62 | 31 | 12 |
| Handoff only | 7 | 16 | 16 | 9 |
| Spoon placement | 2 | 2 | 1 | 0 |
| Unreachable grasp | 0 | 16 | 39 | 55 |
| RGB visibility | 0 | 0 | 0 | 0 |
| Fork correction exhausted | 0 | 1 | 13 | 22 |
| Collision | 0 | 3 | 0 | 0 |
| Fork placement + handoff | 0 | 0 | 0 | 2 |
| Unknown | 0 | 0 | 0 | 0 |

Success plus mutually exclusive terminal-failure categories sums to 100 at every severity in each condition. These endpoint categories are not a complete causal accounting of all within-trajectory problems. No normal/fallback per-seed success discordance occurs at any severity (paired exact p=1); this is not equivalence or proof of identical execution. The privileged diagnostic is not deployable perception.

| Selected diagnostic | Case unit / denominator | Recorded mechanism counts |
| --- | --- | --- |
| Fork recovery | 36 seed–severity cases; 28 seeds; 72 handler events | 36 schedules; 36 already-attempted rejections |
| Handoff | 50 seed–severity cases; 28 seeds | 39 absent retention after release; 8 retention not certified; 3 no dual grasp |

Selected cases reuse seeds across severity and are conditioned on failure; counts are not population prevalence estimates. The severity seed block 3001–3100 differs from nominal recovery seeds 2001–2100. Readiness and the failed dwell confirmation remain distinct studies, not additional rows of these selected diagnostics.

Full precision and source selectors: [table-s3-robustness.json](table-s3-robustness.json) and [provenance](table-s3-robustness.provenance.json). Descriptive republication of frozen records; no new experiments.
