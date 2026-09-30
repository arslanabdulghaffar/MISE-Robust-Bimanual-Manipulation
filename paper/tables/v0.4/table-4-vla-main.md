# Table 4. Classifier populations and model variation

Corrected task-specific progress classification in two test populations. Metrics are percentages reported as mean ± sample SD across five frozen training seeds (42, 123, 2026, 3407, 7777); SD is in percentage points, not a confidence interval. The same models share each population, and each image contributes three dependent command examples. These are classifier scores, not physical task success.

| Population | Represented / attempted trajectories | Images | Frame–command records |
| --- | --- | --- | --- |
| Inspected fixed | 4 / 5 | 555 | 1,665 |
| Fresh nominal | 24 / 25 | 3,360 | 10,080 |

| Population | Accuracy (%) | Macro recall (%) | Macro F1 (%) |
| --- | --- | --- | --- |
| Inspected fixed | 100.000 ± 0.000 | 100.000 ± 0.000 | 100.000 ± 0.000 |
| Fresh nominal | 97.333 ± 0.013 | 96.333 ± 0.012 | 96.926 ± 0.012 |

The fixed test was already inspected and represents only four trajectories; failed source 62001 is absent. Fresh collection remains success-conditioned within the same bounded task distribution: failed source 8024 contributes no classifier records. Across fresh sources, each model has 0/24 all-example-perfect trajectories (Wilson 95% CI 0–13.798%), not 0/24 successful robot tasks. Full model rows, corrected image/language target definitions, interventions, exact identity checks, and separate trajectory variation are in [Supplementary Table S4](table-s4-vla.md).

Full precision and source selectors: [table-4-vla-main.json](table-4-vla-main.json) and [provenance](table-4-vla-main.provenance.json). Descriptive republication of frozen records; no new experiments.
