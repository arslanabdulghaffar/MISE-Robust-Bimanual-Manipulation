# Table 4. Corrected five-seed reproducibility and fresh holdout

## A. Test populations and dependence

| Population | Planned / represented trajectories | Unique images | Frame-command examples | Models | Scope |
| --- | --- | --- | --- | --- | --- |
| Corrected inspected fixed test | 5 / 4 | 555 | 1,665 | Same five seeds | Previously inspected; planned seed 62001 unrepresented |
| Fresh trajectory holdout | 25 / 24 | 3,360 | 10,080 | Same five seeds | Failed source 8024 retained in collection accounting; zero classifier examples |

All exact image-hash, path, trajectory-seed, and recorded image-command overlap checks are zero; fresh sources are compared with every original split. These checks do not exclude visually similar trajectories. Legacy contaminated-checkpoint scores are excluded. The corrected models use train-only objective statistics. Five models do not create five new test populations; each image contributes three dependent commands.

## B. Classifier metrics and image intervention

All entries are percentages; mean ± sample SD uses five training seeds (SD shown in percentage points, not a confidence interval). Main-table metrics are rounded to three decimals; the accompanying JSON retains full precision.

| Population / training seed | Accuracy | Macro recall | Macro F1 | Original phase image¹ | Different-phase image¹ |
| --- | --- | --- | --- | --- | --- |
| Inspected fixed: each of 42, 123, 2026, 3407, 7777 | 100.000 | 100.000 | 100.000 | 100.000 | 0.000 |
| Fresh / 42 | 97.331 | 96.330 | 96.923 | 96.399 | 3.244 |
| Fresh / 123 | 97.341 | 96.341 | 96.933 | 96.429 | 3.244 |
| Fresh / 2026 | 97.341 | 96.341 | 96.933 | 96.429 | 3.244 |
| Fresh / 3407 | 97.341 | 96.341 | 96.933 | 96.429 | 3.244 |
| Fresh / 7777 | 97.312 | 96.314 | 96.905 | 96.369 | 3.244 |
| Inspected fixed / model mean ± SD | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 | 0.000 ± 0.000 |
| Fresh / model mean ± SD | 97.333 ± 0.013 | 96.333 ± 0.012 | 96.926 ± 0.012 | 96.411 ± 0.027 | 3.244 ± 0.000 |

¹Same broad command; the original image is replaced by another execution-phase image. This dedicated intervention uses 555 images/model on the fixed test and 3,360 images/model on fresh data, not 1,665 or 10,080 independent pairs.

## Supplement to Table 4. Full bounded intervention metrics

| Population / seed | Original phase (%) | Different phase (%) | Visual drop (pp) | Matching command (%) | Blocked command (%) | Both correct (%) |
| --- | --- | --- | --- | --- | --- | --- |
| Inspected / 42 | 100.000 | 0.000 | 100.000 | 100.000 | 100.000 | 100.000 |
| Inspected / 123 | 100.000 | 0.000 | 100.000 | 100.000 | 100.000 | 100.000 |
| Inspected / 2026 | 100.000 | 0.000 | 100.000 | 100.000 | 100.000 | 100.000 |
| Inspected / 3407 | 100.000 | 0.000 | 100.000 | 100.000 | 100.000 | 100.000 |
| Inspected / 7777 | 100.000 | 0.000 | 100.000 | 100.000 | 100.000 | 100.000 |
| Fresh / 42 | 96.399 | 3.244 | 93.155 | 96.429 | 99.167 | 96.429 |
| Fresh / 123 | 96.429 | 3.244 | 93.185 | 96.429 | 99.167 | 96.429 |
| Fresh / 2026 | 96.429 | 3.244 | 93.185 | 96.429 | 99.167 | 96.429 |
| Fresh / 3407 | 96.429 | 3.244 | 93.185 | 96.429 | 99.167 | 96.429 |
| Fresh / 7777 | 96.369 | 3.244 | 93.125 | 96.429 | 99.137 | 96.399 |
| Inspected / model mean ± SD | 100.000 ± 0.000 | 0.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 |
| Fresh / model mean ± SD | 96.411 ± 0.027 | 3.244 ± 0.000 | 93.167 ± 0.027 | 96.429 ± 0.000 | 99.161 ± 0.013 | 96.423 ± 0.013 |

Instruction columns use the same image under matching versus incompatible fixed instructions: 555 or 3,360 image pairs per model; ‘both correct’ requires both labels correct. These are bounded template interventions, not arbitrary language understanding.

Separate trajectory unit: the 24 five-model-mean fresh trajectory accuracies average 97.330029% with trajectory sample SD 0.284916 pp (range 96.859903–97.748918%). Every model has 0/24 all-example-perfect trajectories; the shared all-five-perfect criterion is also 0/24 (saved Wilson 95% interval 0.000–13.798%). This is classification perfection, not robot-task success. No frame-based significance test or pooled model/frame confidence interval is reported.

Sources and exact selectors are in `table-4-vla.provenance.json`; model metrics, interventions, denominator hierarchy, split checks, and trajectory variation are retained in `table-4-vla.json`. The fresh macro-F1 SD is 0.012458 pp (0.012 to three decimals), correcting the older prose-only 0.013 rounding.
