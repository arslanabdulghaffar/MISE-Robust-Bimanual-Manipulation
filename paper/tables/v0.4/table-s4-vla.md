# Supplementary Table S4. Complete classifier and intervention records

Corrected task-specific progress classification in two test populations. Metrics are percentages reported as mean ± sample SD across five frozen training seeds (42, 123, 2026, 3407, 7777); SD is in percentage points, not a confidence interval. The same models share each population, and each image contributes three dependent command examples. These are classifier scores, not physical task success. The following split blocks preserve all per-model metrics and bounded interventions, with original-label agreement explicitly distinguished from replacement-label correctness.

## Previously inspected fixed test

4 represented / 5 attempted trajectories; 555 images; 1,665 dependent frame–command examples per model.

| Training seed | Accuracy (%) | Macro recall (%) | Macro F1 (%) |
| --- | --- | --- | --- |
| 42 | 100.000 | 100.000 | 100.000 |
| 123 | 100.000 | 100.000 | 100.000 |
| 2026 | 100.000 | 100.000 | 100.000 |
| 3407 | 100.000 | 100.000 | 100.000 |
| 7777 | 100.000 | 100.000 | 100.000 |
| Model mean ± sample SD | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 |

| Training seed | Original-image agreement (%) | Swapped-image agreement (%) | Drop (pp) |
| --- | --- | --- | --- |
| 42 | 100.000 | 0.000 | 100.000 |
| 123 | 100.000 | 0.000 | 100.000 |
| 2026 | 100.000 | 0.000 | 100.000 |
| 3407 | 100.000 | 0.000 | 100.000 |
| 7777 | 100.000 | 0.000 | 100.000 |
| Model mean ± sample SD | 100.000 ± 0.000 | 0.000 ± 0.000 | 100.000 ± 0.000 |

| Training seed | Matching command (%) | Incompatible → WAIT (%) | Both correct (%) |
| --- | --- | --- | --- |
| 42 | 100.000 | 100.000 | 100.000 |
| 123 | 100.000 | 100.000 | 100.000 |
| 2026 | 100.000 | 100.000 | 100.000 |
| 3407 | 100.000 | 100.000 | 100.000 |
| 7777 | 100.000 | 100.000 | 100.000 |
| Model mean ± sample SD | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 |

## Fresh nominal holdout

24 represented / 25 attempted trajectories; 3,360 images; 10,080 dependent frame–command examples per model.

| Training seed | Accuracy (%) | Macro recall (%) | Macro F1 (%) |
| --- | --- | --- | --- |
| 42 | 97.331 | 96.330 | 96.923 |
| 123 | 97.341 | 96.341 | 96.933 |
| 2026 | 97.341 | 96.341 | 96.933 |
| 3407 | 97.341 | 96.341 | 96.933 |
| 7777 | 97.312 | 96.314 | 96.905 |
| Model mean ± sample SD | 97.333 ± 0.013 | 96.333 ± 0.012 | 96.926 ± 0.012 |

| Training seed | Original-image agreement (%) | Swapped-image agreement (%) | Drop (pp) |
| --- | --- | --- | --- |
| 42 | 96.399 | 3.244 | 93.155 |
| 123 | 96.429 | 3.244 | 93.185 |
| 2026 | 96.429 | 3.244 | 93.185 |
| 3407 | 96.429 | 3.244 | 93.185 |
| 7777 | 96.369 | 3.244 | 93.125 |
| Model mean ± sample SD | 96.411 ± 0.027 | 3.244 ± 0.000 | 93.167 ± 0.027 |

| Training seed | Matching command (%) | Incompatible → WAIT (%) | Both correct (%) |
| --- | --- | --- | --- |
| 42 | 96.429 | 99.167 | 96.429 |
| 123 | 96.429 | 99.167 | 96.429 |
| 2026 | 96.429 | 99.167 | 96.429 |
| 3407 | 96.429 | 99.167 | 96.429 |
| 7777 | 96.429 | 99.137 | 96.399 |
| Model mean ± sample SD | 96.429 ± 0.000 | 99.161 ± 0.013 | 96.423 ± 0.013 |

Image intervention: the same broad command is paired with the original or a different execution-phase image, using 555 image pairs/model on fixed data and 3,360/model on fresh data. Both scores retain the original image's controller-phase target. Swapped-image agreement is not accuracy against the replacement image's phase. Drop is original minus swapped agreement, not an independent paired causal-effect estimate.

Language intervention: on the same image, matching commands target the recorded source-controller phase; incompatible commands target WAIT class 0. ‘Both correct’ requires both predictions correct. There are 555 or 3,360 image pairs/model, not 1,665 or 10,080 independent pairs. Fixed templates do not establish arbitrary language understanding.

The fixed test was previously inspected; failed source 62001 is unrepresented. Fresh collection attempted 25 sources, represents 24 successful sources, and retains failed 8024 in collection accounting with zero classifier examples. Exact image-hash/path/trajectory-seed/recorded-command overlap checks against all original splits are zero; this does not exclude visually similar trajectories. Corrected models use train-only objective statistics; contaminated legacy-checkpoint scores are excluded.

Separate trajectory unit: 24 five-model-mean accuracies have mean 97.330029%, sample SD 0.284916 pp, and range 96.859903–97.748918%. Each model has 0/24 all-example-perfect trajectories; the all-five-perfect criterion is also 0/24 (Wilson 95% CI 0–13.798%). This is classification perfection, not task success. No independent-frame significance test or pooled model/frame CI is reported.

Full precision and source selectors: [table-s4-vla.json](table-s4-vla.json) and [provenance](table-s4-vla.provenance.json). Descriptive republication of frozen records; no new experiments.
