# Reviewer A3 — saved-data uncertainty supplement

## Prospective computation choices

These choices were recorded on 2026-10-01 before this supplement's uncertainty computation. This is an author-authorized, retrospective saved-data analysis of the frozen research state `f5f244702b76d17f03cc5ec73e8b7bd7543b8942`, not a preregistration of the original experiments. No robot episode, model call, new corruption, training, gate change, manuscript revision or Experiment C is authorized here.

The available clean fresh-holdout artifact contains exact per-checkpoint/per-trajectory confusion matrices and record denominators for 24 represented trajectories and five fixed checkpoints. It does not contain clean per-record predictions; confusion counts are sufficient for accuracy resampling, but unavailable prediction identities will not be reconstructed. The selected OOD artifacts also retain ordered predictions and the same trajectory summaries. The failed attempted source 8024 has no evaluation records and remains excluded from this success-conditioned classifier population, not imputed as classification failure. The collection remains 25 attempted, 24 represented.

The primary supplementary offline estimator is the existing **record-weighted accuracy, averaged equally over the five fitted checkpoints**. For each of 10,000 bootstrap draws, sample 24 represented trajectory IDs with replacement using NumPy `Generator(PCG64(271828))`. Keep each trajectory's dependent image/command records intact. Use the same trajectory multiplicities across all five models and all six selected conditions: clean, strong brightness, strong contrast, strong Gaussian blur, strong combined brightness/language, and language set 3. Pool correct counts and denominators within each sampled trajectory multiset for each fixed model, then average models. Do not resample models, individual images or command records. Paired clean-minus-condition drops use the same draw for both conditions. Report nominal pointwise 95% percentile intervals using linear-interpolation 2.5/97.5 percentiles, not simultaneous or exact intervals.

Separately summarize the 24 trajectory-specific five-model mean accuracies (median, 25th/75th percentiles, IQR, minimum, maximum and imperfect counts), and retain per-model values. These unweighted trajectory distributions are not substituted for the original record-weighted point estimate. All saved point estimates must be checked against recovered exact counts before any bootstrap.

Whole-cluster resampling follows the dependence-preserving motivation of [Field and Welsh (2007), *Bootstrapping clustered data*, JRSS B 69(3):369–390](https://doi.org/10.1111/j.1467-9868.2007.00593.x). The exact finite-panel ratio estimator and percentile choices above are MISE analysis choices; that paper does not guarantee coverage for this small, selected simulator sample. These intervals cannot repair successful-source conditioning, restricted task/view diversity, deterministic sampling, or unobserved failed trajectory 8024, and do not establish broad task/domain generalization.

Matched binary supplements will preserve complete paired environment outcomes and use the independently validated Tango paired-score risk-difference interval, with candidate minus reference as the sign convention. Planned comparisons are adaptive versus none/blind/direct-only/cautious-only; gated dwell versus baseline for full-task success (100 assigned environments) and certified handoff (the exact common 93 reached environments); prior clean versus strong contrast (30); and each of five clean learned checkpoints versus each of two deterministic controls (50 shared environments). These are retrospective nominal 95% intervals, not new confirmatory tests or multiplicity-adjusted claims. Zero discordance will not be interpreted as equivalence or noninferiority. No study outcomes are computed until the paired method and its boundary tests are ready.

Experiment A's three `TECHNICAL_MISSING_INTERRUPTION` slots, 200-slot assigned denominator, withheld primary/macro contrasts and blocked bootstrap remain untouched. Optional bounds are omitted: without missing truths and decisions, an additional bound would not restore the registered estimator or resolve the already observed absence of learned vetoes. No imputation or Experiment-A bootstrap will be performed.

## Completed analysis and preservation

The single exclusive artifact computation completed after all 15 synthetic analyzer tests passed. The independently implemented paired-score utility also passed 21 pure numerical/reference tests before use. The new result is [reviewer_a3_uncertainty.json](../../artifacts/research/reviewer_a3_uncertainty.json); the generator is [analyze_reviewer_a3_uncertainty.py](../../scripts/analyze_reviewer_a3_uncertainty.py), with [synthetic tests](../../tests/test_reviewer_a3_uncertainty.py). No episode, model call, image transformation, training, new corruption or manuscript edit was performed. Existing files were read-only and checked byte-for-byte against the frozen Git base before analysis and checked again before output creation.

The output binds 17 frozen input files and both analysis implementation hashes. Every selected OOD prediction vector was independently counted against saved aggregate and per-trajectory confusion matrices, exact ordered record IDs, class supports, checkpoint identities and denominators. Clean accuracy counts were recovered only from saved per-trajectory confusion matrices. Their sums reproduce the saved aggregate points within absolute floating-point tolerance `1e-12`; the clean re-derived panel mean differs from its serialized original by one floating-point rounding unit, not by a changed estimate. No absent clean prediction identities were reconstructed. All 17 paired comparisons require unique complete matched environment IDs and literal Boolean outcomes.

Bootstrap provenance is `PCG64`, seed `271828`, 10,000 draws of 24 whole trajectories. The shared `10000 × 24` multiplicity array, encoded C-order little-endian signed int64, has SHA-256 `9d3852f80303959d8b085e4f274d259f268749eda29c5f01a29f533e14a66bd3`. The artifact retains exact correct counts, record denominators, condition settings, individual model estimates/intervals, trajectory distributions and matched transition seed IDs. This is an accuracy supplement: no new macro-F1, class-recall, causal-error-agreement or clean per-record prediction analysis is asserted.

## A1 — fresh trajectory uncertainty

The preserved record-weighted, five-fixed-model mean accuracy is **97.3333%**, with a nominal trajectory-cluster percentile 95% interval **[97.2209%, 97.4450%]**. The originally reported fitted-model sample SD is **0.0129349 percentage points**; it is not this interval and is not uncertainty over new environments. The five models share the same 24 source trajectories, rather than providing 120 independent trajectory observations.

For the separate unweighted distribution of 24 trajectory-specific five-model mean accuracies, the median is **97.3430%**, Q1–Q3 **97.1014–97.5845%**, IQR **0.4831 percentage points**, and range **96.8599–97.7489%**. All **24/24** trajectories contain at least one classification error for **each** of the five models; none is all-records-perfect. This does not mean the corresponding physical episodes failed: classifier correctness and physical completion remain distinct endpoints.

The classification population is 10,080 dependent frame-command records from 3,360 images in 24 represented trajectories. The attempted collection remains 25 sources, of which failed source 8024 has no classifier evaluation records. The narrow conditional interval reflects modest variation among these represented trajectories in one simulator/task/view; it neither includes the absent source nor estimates broad novel-task, real-robot, new-camera or arbitrary-domain performance.

## A2 — paired offline OOD uncertainty

All rows use the same 24 trajectory multiplicities, all five frozen models and their saved 10,080 ordered records per condition. Accuracy is percent; drops are percentage points, **clean minus condition**. Intervals are nominal, pointwise and approximate—not simultaneous across the six displayed conditions or all 25 original conditions.

| Saved condition | Exact saved setting | Accuracy, 95% interval (%) | Paired drop, 95% interval (pp) |
| --- | --- | --- | --- |
| Clean | Original images and commands | 97.3333 [97.2209, 97.4450] | 0 [0, 0] by identity |
| Strong brightness | Factor 0.45 | 85.6111 [84.9008, 86.1619] | 11.7222 [11.1679, 12.4447] |
| Strong contrast | Factor 0.25 | 60.3056 [59.8313, 60.7609] | 37.0278 [36.5131, 37.5553] |
| Strong Gaussian blur | Radius 3 pixels at native resolution | 80.0675 [79.6146, 80.4768] | 17.2659 [16.8162, 17.7519] |
| Strong combined | Brightness factor 0.45 and language set 2 | 78.9921 [78.4848, 79.4115] | 18.3413 [17.8910, 18.8702] |
| Language set 3 | Saved novel command templates; unchanged tokenizer | 87.8552 [87.6803, 88.0357] | 9.4782 [9.3160, 9.6415] |

The clean-versus-itself drop is identically zero by construction; it is not a confidence interval for equivalence of distinct conditions. These six settings were chosen prospectively for this retrospective supplement, not selected by interval significance. They do not stand for every corruption family/severity, and their uncertainty does not include re-training, generating new corruptions or changing language templates. Finite fitted-model variation remains separately available in the artifact; no model-seed bootstrap was performed.

## A3 — paired binary effect intervals

The effect is **candidate minus reference**. The nominal 95% Tango paired-score interval is obtained by score-test inversion without continuity correction. It is not an exact interval or a subtraction of marginal Wilson intervals. The exact two-sided McNemar p values below are separately reproduced for traceability; they are not the test inverted for the score interval. Full derivation, original primary-source anchors, boundary handling and numerical checks are in [paired-binary-interval-method.md](paired-binary-interval-method.md), following [Tango (1998), *Statistics in Medicine* 17:891–908, equations 24–26, 33–34](https://www.eiti.uottawa.ca/~nat/Courses/csi5388/Tango.paired.pdf).

Transition order is `(both success, reference only, candidate only, neither success)`. These are retrospective supplementary intervals, not a newly declared confirmatory family. Original significance/multiplicity interpretations are unchanged; the displayed intervals are not multiplicity-adjusted and no new significance claim is made from them.

| Candidate − reference | Matched endpoint / n | Reference → candidate successes | Transitions | Effect and 95% score interval (pp) | Exact McNemar p |
| --- | --- | --- | --- | --- | --- |
| Adaptive − none | Full task / 100 | 15 → 96 | (15, 0, 81, 4) | +81.0000 [72.2212, 87.4852] | 8.2718×10⁻²⁵ |
| Adaptive − blind retry | Full task / 100 | 15 → 96 | (15, 0, 81, 4) | +81.0000 [72.2212, 87.4852] | 8.2718×10⁻²⁵ |
| Adaptive − direct only | Full task / 100 | 86 → 96 | (86, 0, 10, 4) | +10.0000 [5.5229, 17.4366] | 0.001953125 |
| Adaptive − cautious only | Full task / 100 | 93 → 96 | (93, 0, 3, 4) | +3.0000 [−0.8103, 8.4519] | 0.25 |
| Gated dwell − baseline | Full task / 100 | 63 → 68 | (62, 1, 6, 31) | +5.0000 [−0.2472, 11.6487] | 0.125 |
| Gated dwell − baseline | Certified handoff, common reached / 93 | 68 → 73 | (66, 2, 7, 18) | +5.3763 [−1.1519, 12.9671] | 0.1796875 |
| Strong contrast − clean, model 2026 | Full task / 30 | 29 → 0 | (0, 29, 0, 1) | −96.6667 [−99.4091, −74.3424] | 3.72529×10⁻⁹ |
| Each clean VLA model − each control; ten separate comparisons | Full task / 50 per comparison | 47 → 47 | (47, 0, 0, 3) for every comparison | 0.0000 [−7.1348, 7.1348] each | 1 each |

The last row abbreviates ten individually retained artifact records: seeds `42,123,2026,3407,7777`, each versus `ungated` and `oracle`. Here `oracle` means the **structural expected-phase gate**, not a privileged physical/perception oracle. All ten use the same 50 environments, not 500 independent environments; the full clean study's 350 episode executions likewise do not supply 350 independent environments. Zero discordance leaves a score-interval radius `z²/(50+z²) = 7.1348` percentage points. Identical observed vectors therefore do not establish equivalence, noninferiority or a useful veto benefit.

Recovery uses matched seeds 2001–2100. Its historical local execution HEAD is not established by later archival commits, and the direct/cautious comparisons change candidate availability rather than isolating ranking among the same full registry. These limitations remain unresolved by a new interval. Dwell uses 7001–7100; the exact same 93 environments reached handoff in both compared arms, verified before calculating the conditional handoff endpoint. The seven unreached environments remain in the separate 100-environment full-task endpoint. The prior contrast comparison uses 9101–9130 and one fitted checkpoint only; it is not evidence about the full model panel or new contrast/task domains. No new Experiment B result is included here.

## A4 — Experiment A remains blocked as registered

The analyzer checked the existing accounting and uncertainty artifacts without changing them: **200 assigned slots, 197 recorded physical states, and three `TECHNICAL_MISSING_INTERRUPTION` slots**—11024/B3/disturbance and 11024/B5/both assignments. The primary paired difference remains null/withheld, the original uncertainty artifact remains `blocked_missing_state_records` with empty intervals, and bootstrap execution remains false. No source is replaced, no missing observation is imputed and no assignment is converted into physical validity/failure. This supplement computes no alternative Experiment A bound or primary estimate.

## Exact source map and reproducibility

All paths below are relative to the repository; complete SHA-256 values and selectors are in artifact `sources`. Array model order is `offline.fixed_model_seeds`; trajectory order is `offline.represented_trajectory_ids`; condition order is `offline.paired_conditions`. Output accuracy and effect values are stored as proportions unless explicitly suffixed `percentage_points`.

| Frozen input | Selectors used / analysis unit |
| --- | --- |
| `artifacts/research/vla_fresh_holdout_five_seed.json` | `per_model_seed[*].per_trajectory.<seed>.confusion_matrix_true_rows_predicted_columns`, `.examples`, `.accuracy`; `frame_command_metrics`; `source_outcomes`; 24 intact trajectories × five fixed models |
| `artifacts/research/vla_fresh_holdout_audit.json` | `examples_per_trajectory`, `represented_seed_ids`, `fresh_records_sha256`; exact record population |
| `data/vla_planner_fresh_holdout_v1/records.jsonl` | Ordered `seed,frame,kind,label,image,split`; 10,080 dependent records / 3,360 images |
| `eval/research/vla_ood_protocol.yaml` | Frozen protocol bytes bound by the saved OOD artifacts; saved original transformations remain unchanged |
| `artifacts/research/vla_ood_five_seed.json` | `conditions[*].condition`, `.model_seed_variation.accuracy`, `.per_model_seed`; preserved original points |
| `artifacts/research/vla_ood_per_condition/{brightness_strong,contrast_strong,gaussian_blur_strong,combined_strong,language_3}.json` | `per_seed[*].predictions`, `.per_trajectory`, `.frame_command_metrics`, `.checkpoint_sha256`; paired trajectory/model counts, no new inference |
| `artifacts/research/recovery_comparison_100.json` | `variants.{adaptive,none,blind_retry}.results[*].{seed,success}`; 100 matched environments |
| `artifacts/research/recovery_candidate_ablation_100.json` | `variants.{direct_only,cautious_only}.results[*].{seed,success}`; the same 100 matched environment IDs |
| `artifacts/research/handoff_dwell_confirm_100.json` | `variants.{baseline,gated_dwell}.results[*].{seed,full_task_success,handoff_complete,reached_handoff}`; matched 100 and exact common 93 |
| `artifacts/research/vla_closed_loop_contrast.json` | `variants.{vla_clean,vla_strong}.results[*].{seed,success}`; 30 matched environments, model 2026 |
| `artifacts/research/vla_closed_loop_50.json` | `variants.{ungated,oracle,vla_42,vla_123,vla_2026,vla_3407,vla_7777}.results[*].{seed,success}`; 50 matched environments |
| `artifacts/research/useful_veto_analysis.json` and `useful_veto_uncertainty.json` | `recovery_accounting`, `multimodal_primary.primary_paired_difference_vs_control`, `status`, `intervals`; preservation-only checks |

Validation command: `python3 -m unittest discover -s tests -p test_reviewer_a3_uncertainty.py -v`. The one-time analysis command was `python3 scripts/analyze_reviewer_a3_uncertainty.py`; rerunning against the now-existing output correctly raises `FileExistsError` before scientific reads or calculation. The artifact must not be overwritten. Analysis generation and table rendering are not new research experiments.
