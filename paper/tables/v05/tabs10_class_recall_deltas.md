**Table S10. Complete signed class-recall differences for all frozen offline conditions.**

Each condition-row cell is the archived fixed-five-checkpoint mean of **clean recall minus condition recall**, multiplied by 100 to display percentage points (pp); the separate support row gives record counts. Positive values indicate lower recall under the condition; negative values indicate higher recall; zero indicates identical recall, not an equivalence test. Language conditions are named categories, not ordinal severity values. This numerical table replaces the earlier asymmetric signed-color display while preserving every condition and class.

| Condition | C0 | C1 | C2 | C3 | C4 | C5 | C6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Support per model | 3360 | 1008 | 912 | 1344 | 768 | 1296 | 1392 |
| clean | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| language_1 | +0.798 | 0.000 | 0.000 | 0.000 | 0.000 | -0.031 | 0.000 |
| language_2 | +14.006 | 0.000 | 0.000 | 0.000 | +17.500 | +0.015 | 0.000 |
| language_3 | +14.714 | +20.000 | 0.000 | +19.286 | -0.026 | +0.031 | 0.000 |
| brightness_mild | +0.006 | 0.000 | 0.000 | 0.000 | -0.156 | +0.031 | 0.000 |
| brightness_moderate | +0.006 | 0.000 | 0.000 | 0.000 | -0.521 | +0.046 | 0.000 |
| brightness_strong | +1.214 | +0.020 | +0.132 | +42.351 | +3.568 | +27.099 | +13.764 |
| contrast_mild | +0.006 | 0.000 | 0.000 | 0.000 | -0.521 | +0.015 | 0.000 |
| contrast_moderate | -0.060 | 0.000 | 0.000 | 0.000 | -1.667 | +0.494 | -1.149 |
| contrast_strong | +7.565 | +13.988 | +6.425 | +87.530 | +65.990 | +81.867 | +38.391 |
| gaussian_blur_mild | 0.000 | 0.000 | 0.000 | 0.000 | -0.026 | +0.015 | 0.000 |
| gaussian_blur_moderate | +0.048 | 0.000 | 0.000 | 0.000 | -4.583 | +1.065 | +0.043 |
| gaussian_blur_strong | +1.893 | +0.218 | -0.351 | +24.077 | +20.312 | +69.136 | +21.710 |
| gaussian_noise_mild | 0.000 | 0.000 | 0.000 | 0.000 | -0.052 | 0.000 | 0.000 |
| gaussian_noise_moderate | +0.006 | 0.000 | 0.000 | 0.000 | -0.182 | +0.062 | 0.000 |
| gaussian_noise_strong | +0.024 | 0.000 | 0.000 | 0.000 | -1.172 | +0.201 | +0.144 |
| jpeg_mild | +0.006 | 0.000 | 0.000 | 0.000 | 0.000 | +0.015 | 0.000 |
| jpeg_moderate | +0.006 | 0.000 | 0.000 | 0.000 | 0.000 | +0.046 | 0.000 |
| jpeg_strong | 0.000 | 0.000 | 0.000 | 0.000 | -0.104 | -0.015 | 0.000 |
| occlusion_mild | 0.000 | 0.000 | 0.000 | 0.000 | -0.156 | +0.046 | +0.014 |
| occlusion_moderate | +0.060 | +0.079 | 0.000 | +0.089 | +0.182 | +0.139 | +0.431 |
| occlusion_strong | +0.500 | +2.282 | 0.000 | +1.190 | +1.536 | +0.664 | +0.517 |
| combined_mild | +14.000 | 0.000 | 0.000 | 0.000 | +17.266 | +0.077 | -0.014 |
| combined_moderate | +13.464 | 0.000 | 0.000 | 0.000 | +17.005 | +0.077 | -0.158 |
| combined_strong | +9.530 | +12.599 | -0.307 | +38.467 | +37.109 | +32.083 | +13.405 |

C0 = command-mismatch WAIT/BLOCKED; C1 = drawer/mug stage; C2 = plate; C3 = retrieval; C4 = handoff; C5 = spoon placement; C6 = fork placement. Support counts are true-label records per model and remain identical across conditions. These labels are controller-phase/command-match targets, not physical-validity truth.

Every row uses the same 24 represented successful trajectories and 10,080 dependent image–command records per model; the five checkpoints are fixed fits (42, 123, 2026, 3407, 7777). Model averaging does not create independent environment replication or a trajectory confidence interval. No estimator, uncertainty calculation, or inference was rerun. The only arithmetic is stored mean × 100; displayed values are rounded to three decimals. Full precision, per-cell source selectors, supports, and original stored means are retained in `tabs10_class_recall_deltas.json` and `.csv`.

Source: `artifacts/research/vla_ood_five_seed.json`, `conditions[].per_class[class_id].clean_minus_condition.recall.mean` and `.support_per_model`; SHA-256 `06af84eeeac91de94f5a3b5ee6ba5a18aad083769b09731b1518a4415d5c0778`, byte-identical to frozen research HEAD `16166b661d4d593e43d005cb24e2e7f35fc6487f`. See E16 and reviewer item F7.
