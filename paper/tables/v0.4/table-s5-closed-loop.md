# Supplementary Table S5. Complete matched closed-loop records

Physical task success and paired tests in two separate matched simulation studies. Clean integration uses 50 environments (9001–9050), two controls, and five VLA checkpoints; targeted gate-input contrast uses 30 environments (9101–9130) and checkpoint 2026 only. Wilson 95% intervals describe marginal success rates, not paired effects. No model–environment pooling or equivalence claim is made. All seven clean variants, four contrast variants, and all registered pairwise tests are retained; this expands Table 5 without increasing the independent sample sizes.

Exact estimates and paired tests complement Figures E–F's seed patterns and failure mechanism; these are separate seed blocks.


#### A. Clean study: 50 matched environments (9001–9050), five models


| Variant | Success | Wilson 95% (%) | Gate-stop episodes | Physical failures† | Gate decisions E / C / R |
| --- | --- | --- | --- | --- | --- |
| Ungated | 47/50 | 83.783–97.939 | 0/50 | 3 | — (no callback) |
| Structural | 47/50 | 83.783–97.939 | 0/50 | 3 | 300 / 0 / 0 |
| VLA 42 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |
| VLA 123 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |
| VLA 2026 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |
| VLA 3407 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |
| VLA 7777 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |


#### B. Contrast study: 30 matched environments (9101–9130), model 2026 only


| Variant | Success | Wilson 95% (%) | Gate-stop episodes | Physical failures† | Gate decisions E / C / R |
| --- | --- | --- | --- | --- | --- |
| Ungated | 29/30 | 83.330–99.409 | 0/30 | 1 | — (no callback) |
| Clean | 29/30 | 83.330–99.409 | 0/30 | 1 | 60 / 120 / 0 |
| Moderate 0.5 | 29/30 | 83.330–99.409 | 0/30 | 1 | 60 / 120 / 0 |
| Strong 0.25 | 0/30 | 0.000–11.351 | 30/30 | 0† | 30 / 60 / 30 |

†All strong-condition episodes stop at authorization before phase 4. The zero in this endpoint category reflects early truncation, not improved physical reliability or successful evaluation of the unexecuted suffix.


#### C. Paired comparisons


Tuple order: both succeed / reference only / candidate only / neither. Effect = candidate minus reference, in percentage points.

| Study | Reference → candidate | Matched tuple | Effect (pp) | Exact p | Holm p |
| --- | --- | --- | --- | --- | --- |
| Clean | Structural → VLA 123 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Ungated → VLA 123 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Structural → VLA 2026 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Ungated → VLA 2026 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Structural → VLA 3407 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Ungated → VLA 3407 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Structural → VLA 42 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Ungated → VLA 42 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Structural → VLA 7777 | 47/0/0/3 | +0.000 | 1 | 1 |
| Clean | Ungated → VLA 7777 | 47/0/0/3 | +0.000 | 1 | 1 |
| Contrast | Clean → Moderate 0.5 | 29/0/0/1 | +0.000 | 1 | 1 |
| Contrast | Clean → Strong 0.25 | 0/29/0/1 | -96.667 | 3.7252903e-09 | 7.4505806e-09 |


Notes: Wilson intervals are marginal rate intervals, not paired-effect intervals. Exact two-sided McNemar tests use the shared environment seeds. Holm families are ten learned-versus-control comparisons in the clean study and two contrast-versus-clean comparisons in the contrast study; do not pool families or studies. Structural returns the eligible DAG phase and is not a privileged manipulation oracle. Zero discordance/nonsignificance is not equivalence or noninferiority.


Clean physical-score failures are shared seeds 9004, 9007 and 9043. Contrast's shared ungated/clean/moderate physical failure is seed 9111. Strong produces 30 gate stops but only 29 additional failures versus clean. All strong stops occur before phase-4 handoff; zero later physical failures in that row is truncation, not improved physical reliability. Strong has 120 reached decisions; clean/moderate have 180 each. Decisions are not independent task trials.


Integrity checks: 1,451,030 clean-study and 434,595 contrast-study direct-write checks, with zero detected violations; these are correlated implementation checks, not independent safety trials. Inference latency is retained in the supplementary latency assets and the full-precision companion JSON: synchronized calls include runtime copying/preprocessing and first calls, exclude rendering/model loading, and exclude the separately measured contrast preparation in Phase 5.


Gate routes E / C / R mean eligible-phase acceptance / completed-progress acceptance / rejection. Counts are reached decisions, not independent environments. ‘Physical failures’ is the retained physical/controller endpoint category; †the strong zero is right-truncated before handoff. All strong prediction sequences are 1, 1, 2, 2 at eligible phases 1–4: lag relative to completed phase 3, not a temporal decrease in predictions.

Full precision and source selectors: [table-s5-closed-loop.json](table-s5-closed-loop.json) and [provenance](table-s5-closed-loop.provenance.json). Descriptive republication of frozen records; no new experiments.
