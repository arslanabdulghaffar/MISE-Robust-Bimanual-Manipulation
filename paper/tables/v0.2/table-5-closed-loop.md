# Table 5. Matched closed-loop integration and targeted contrast


Exact estimates and paired tests complement Figures E–F's seed patterns and failure mechanism; these are separate seed blocks.


## A. Clean study: 50 matched environments (9001–9050), five models


| Variant | Success | Wilson 95% (%) | Gate-stop episodes | Physical/controller failures | Eligible / completed / reject decisions |
| --- | --- | --- | --- | --- | --- |
| Ungated | 47/50 | 83.783–97.939 | 0/50 | 3 | — (no callback) |
| Structural | 47/50 | 83.783–97.939 | 0/50 | 3 | 300 / 0 / 0 |
| VLA 42 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |
| VLA 123 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |
| VLA 2026 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |
| VLA 3407 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |
| VLA 7777 | 47/50 | 83.783–97.939 | 0/50 | 3 | 100 / 200 / 0 |


## B. Contrast study: 30 matched environments (9101–9130), model 2026 only


| Variant | Success | Wilson 95% (%) | Gate-stop episodes | Physical/controller failures | Eligible / completed / reject decisions |
| --- | --- | --- | --- | --- | --- |
| Ungated | 29/30 | 83.330–99.409 | 0/30 | 1 | — (no callback) |
| Clean | 29/30 | 83.330–99.409 | 0/30 | 1 | 60 / 120 / 0 |
| Moderate 0.5 | 29/30 | 83.330–99.409 | 0/30 | 1 | 60 / 120 / 0 |
| Strong 0.25 | 0/30 | 0.000–11.351 | 30/30 | 0 | 30 / 60 / 30 |


## C. Paired comparisons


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


Integrity checks: 1,451,030 clean-study and 434,595 contrast-study direct-write checks, with zero detected violations; these are correlated implementation checks, not independent safety trials. Inference latency is kept in Figure E and the full-precision companion JSON: synchronized calls include runtime copying/preprocessing and first calls, exclude rendering/model loading, and exclude the separately measured contrast preparation in Phase 5.
