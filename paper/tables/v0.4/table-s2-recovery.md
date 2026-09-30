# Supplementary Table S2. Complete recovery and registry comparisons

Matched full-task recovery evidence on 100 environment seeds (2001–2100), comparing each reference condition with the adaptive registry. Gains/losses count adaptive-only/reference-only successes; Δ is adaptive minus reference in percentage points. Exact two-sided McNemar p values are historical exploratory tests, without a prospectively frozen multiplicity family. Marginal rate intervals use Wilson 95%; all conditions reuse the same environments. This expands main Table 2 without creating new observations.

Matched recovery and complete candidate-registry ablation on scene seeds 2001–2100 (100 episodes per condition). Marginal intervals are 95% Wilson; all paired p values are exact two-sided McNemar and exploratory. Direct-only and cautious-only restrictions also remove the default fork-correction candidate; they do not isolate the ranking rule.

| Condition | Full-task success (rate; 95% Wilson CI) | Recovery attempts, total |
| --- | --- | --- |
| No recovery | 15/100 (15.0%; 9.3–23.3) | 0 |
| Blind retry | 15/100 (15.0%; 9.3–23.3) | 84 |
| Direct-only registry | 86/100 (86.0%; 77.9–91.5) | 84 |
| Cautious-only registry | 93/100 (93.0%; 86.3–96.6) | 84 |
| Adaptive registry | 96/100 (96.0%; 90.2–98.4) | 94 |

Paired transitions are **both successful / reference only / adaptive only / neither**.

| Paired comparison | Transitions | Effect (pp) | Exact p (unadjusted) |
| --- | --- | --- | --- |
| No recovery → adaptive | 15/0/81/4 | +81.0 | 8.27e-25 |
| Blind retry → adaptive | 15/0/81/4 | +81.0 | 8.27e-25 |
| Direct-only → adaptive | 86/0/10/4 | +10.0 | 0.00195312 |
| Cautious-only → adaptive | 93/0/3/4 | +3.0 | 0.25 |

Additional exploratory direct-only → cautious-only contrast: [85, 1, 8, 6] in the order **both / direct-only / cautious-only / neither**, +7.0 pp, p=0.0390625. This is not a multiplicity-adjusted superiority claim.

- Historical development/exploratory recovery evidence, not a prospectively multiplicity-controlled confirmatory family.
- Same 100 seeds underlie all recovery arms; rows and paired contrasts are not independent datasets.
- Direct-only/cautious-only restrict the complete recovery registry; they do not isolate just one corrective motion.
- Frozen archived text records were committed in d9b0291; no rerun was performed for publication.

Sources: `artifacts/research/recovery_comparison_100.json`; `artifacts/research/recovery_candidate_ablation_100.json`. Full-precision values and seed-level outcomes are in the companion JSON.

Full precision and source selectors: [table-s2-recovery.json](table-s2-recovery.json) and [provenance](table-s2-recovery.provenance.json). Descriptive republication of frozen records; no new experiments.
