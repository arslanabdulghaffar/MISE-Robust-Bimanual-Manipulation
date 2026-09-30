# Table 5. Matched clean and contrast evidence

Physical task success and paired tests in two separate matched simulation studies. Clean integration uses 50 environments (9001–9050), two controls, and five VLA checkpoints; targeted gate-input contrast uses 30 environments (9101–9130) and checkpoint 2026 only. Wilson 95% intervals describe marginal success rates, not paired effects. No model–environment pooling or equivalence claim is made.

| Study / condition | Physical successes | Wilson 95% (%) | Gate-stop episodes |
| --- | --- | --- | --- |
| Clean: each of 7 variants | 47/50 | 83.783–97.939 | 0/50 |
| Contrast: ungated, clean, moderate (each) | 29/30 | 83.330–99.409 | 0/30 |
| Contrast: strong | 0/30 | 0.000–11.351 | 30/30 |

| Paired comparison | Gains / losses | Δ (pp) | Exact p | Holm p |
| --- | --- | --- | --- | --- |
| Each VLA − each clean control (10 tests) | 0 / 0 | 0.000 | 1 | 1 |
| Moderate − clean (contrast study) | 0 / 0 | 0.000 | 1 | 1 |
| Strong − clean (contrast study) | 0 / 29 | −96.667 | 3.72529 × 10⁻⁹ | 7.45058 × 10⁻⁹ |

Gains/losses are candidate-only/reference-only physical successes; Δ is candidate minus reference. Exact two-sided McNemar tests use shared seeds. Holm families contain ten learned-versus-control comparisons in the clean study and two corrupted-versus-clean comparisons in the contrast study; the families are not pooled. Moderate and strong contrast factors are 0.5 and 0.25; the controller image is unchanged.

Strong produces 30 pre-handoff gate stops but 29 additional failures because clean already fails seed 9111. Unreached later phases are not successful; their absence of physical-failure labels is truncation, not safer or more reliable manipulation. Clean failures 9004, 9007, and 9043 are shared physical-handoff certification failures, not gate errors. Complete variant rows, all paired tuples, route counts, integrity counts, and timing scope are retained in [Supplementary Table S5](table-s5-closed-loop.md).

Full precision and source selectors: [table-5-closed-loop-main.json](table-5-closed-loop-main.json) and [provenance](table-5-closed-loop-main.provenance.json). Descriptive republication of frozen records; no new experiments.
