# Table 3. Robustness, exclusive failures, and selected mechanism diagnostics

Severity stress and the paired privileged-visibility diagnostic: 100 episodes per row using the same 100 seeds (3001–3100) across severity. Every success and terminal failure is accounted for once.

| Severity | Condition | Success (rate; 95% CI) | Handoff only | Spoon placement | Unreachable grasp | RGB visibility | Fork correction exhausted | Collision | Fork + handoff | Fallback episodes/calls |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1× | RGB | 91/100 (91.0%; 83.8–95.2) | 7 | 2 | 0 | 0 | 0 | 0 | 0 | 0/0 |
| 1× | Privileged fallback | 91/100 (91.0%; 83.8–95.2) | 7 | 2 | 0 | 0 | 0 | 0 | 0 | 0/0 |
| 2× | RGB | 62/100 (62.0%; 52.2–70.9) | 16 | 2 | 12 | 4 | 1 | 3 | 0 | 0/0 |
| 2× | Privileged fallback | 62/100 (62.0%; 52.2–70.9) | 16 | 2 | 16 | 0 | 1 | 3 | 0 | 4/4 |
| 3× | RGB | 31/100 (31.0%; 22.8–40.6) | 16 | 1 | 26 | 26 | 0 | 0 | 0 | 0/0 |
| 3× | Privileged fallback | 31/100 (31.0%; 22.8–40.6) | 16 | 1 | 39 | 0 | 13 | 0 | 0 | 26/37 |
| 4× | RGB | 12/100 (12.0%; 7.0–19.8) | 9 | 0 | 35 | 41 | 1 | 0 | 2 | 0/0 |
| 4× | Privileged fallback | 12/100 (12.0%; 7.0–19.8) | 9 | 0 | 55 | 0 | 22 | 0 | 2 | 41/60 |

Failure columns are integer episode counts, not rates. Success plus the seven failure columns is 100 in every row; unknown categories = 0. No discordant normal/fallback success outcomes occur at any severity (paired exact p=1); this does not establish equivalence.

| Selected diagnostic | Case denominator | Saved mechanism counts |
| --- | --- | --- |
| Fork recovery | 36 seed–severity cases / 28 unique seeds / 72 handler events | 36 recovery schedules; 36 rejects because that candidate was already attempted |
| Handoff | 50 seed–severity cases / 28 unique seeds | 39 never retained after donor release; 8 retention seen but not certified; 3 never established dual grasp |

- Severity uses seeds 3001–3100, distinct from recovery seeds 2001–2100; 1× 91/100 is not a contradictory estimate of the same paired block as 96/100.
- Privileged visibility fallback is diagnostic only; identical binary outcomes do not imply identical trajectories or that vision is irrelevant.
- Terminal failure strings are mutually exclusive endpoint categories, not a complete causal accounting of all failures within each trajectory.
- Fork and handoff traces are outcome-selected repeated seed–severity cases; no population prevalence or confidence intervals are claimed.

Sources: `artifacts/research/robustness_severity_100.json`; `artifacts/research/perception_visibility_ceiling_100.json`; `artifacts/research/fork_recovery_trace.json`; `artifacts/research/handoff_trace.json`.
