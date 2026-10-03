# Experiment B: recovered-final scientific interpretation

## Status and evidence boundary

**The strong-contrast task-success collapse replicated consistently across the complete finite panel of five frozen checkpoints. The rejection locations and illegal predicted classes were not identical across checkpoints.** This is an interpretation of the registered, eligible final analysis, not a new experiment or a manuscript revision.

The Experiment-B/model-seed replication component of **W9 is complete and primary-eligible**: all 450 original gated assignments are COMPLETE with all required gated integrity checks valid. Each of the ten primary comparisons retains all 30 original matched environment seeds, 12001–12030, including 12014. This does not declare the entire reviewer item closed. The [authoritative W9 concern](independent-review-revision-plan.md#w9) also requests an intervention involving an actually invalid task state; Experiment B does not provide that evidence. The separate Experiment-A evidence is not reanalysed or changed here.

Accounting remains **480 assigned: 479 observed completed records and one permanent CLAIMED_INCOMPLETE orphan**. Gated accounting is 450/450; ungated accounting is 29/30. `seed_12014_ungated` retains an UNKNOWN termination cause and is not scored as a failure, replaced, rerun, or imputed. COMPLETE denotes an admitted episode record, not task success. The exact remaining 271 workers were executed once in frozen order, with 271 clean exits, zero new native terminations, no restart, and no systemic STOP. The actual parent exit was 0 and the terminal status was `QUEUE_EXHAUSTED`.

Final analysis ran under pushed execution HEAD `8571dc5e241c6ae781744df818b10427c0afde0b`, following readiness HEAD `df1ccf483868a351dc649c8f28a03cc71cb38d41`. The new exporter returned `EXPORTED_COMPLETE_GATED_PRIMARY` with exit code 0. It invoked the unchanged frozen analysis adapter only after production admission; that adapter independently repeated admission. The exporter performed no model inference, simulator execution, new test, bootstrap, threshold selection, or correlation analysis.

## Registered primary findings

Each entry below has 30 matched environment seeds. Effects are contrast minus clean, in percentage points (pp).

| Frozen checkpoint seed | Clean success | Moderate success | Strong success | Moderate effect (pp) | Strong effect (pp) |
| --- | --- | --- | --- | --- | --- |
| 42 | 30/30 (100%) | 30/30 (100%) | 0/30 (0%) | 0 | −100 |
| 123 | 30/30 (100%) | 30/30 (100%) | 0/30 (0%) | 0 | −100 |
| 2026 | 30/30 (100%) | 30/30 (100%) | 0/30 (0%) | 0 | −100 |
| 3407 | 30/30 (100%) | 30/30 (100%) | 0/30 (0%) | 0 | −100 |
| 7777 | 30/30 (100%) | 30/30 (100%) | 0/30 (0%) | 0 | −100 |

For **each of the five strong-minus-clean comparisons**, all 30 pairs are clean-only successes. The exact two-sided McNemar p-value is `1.862645149230957e-9`; the Holm-adjusted p-value, across the complete family of ten comparisons, is `1.862645149230957e-8`. The nominal 95% Tango (1998) paired-score interval is `[−100, −77.29732136520795]` pp.

For **each of the five moderate-minus-clean comparisons**, all 30 pairs are joint successes, with zero discordant pairs. Raw and Holm-adjusted p-values are both 1, and the nominal 95% Tango interval is `[−11.351339317396873, +11.351339317396873]` pp. These observations do not establish equivalence or noninferiority. The [generated final report](vla-five-checkpoint-contrast-recovered-final.md#registered-primary-results) lists all ten comparisons individually; the machine-readable analysis retains full precision and every transition seed.

The equal-weight fixed-panel mean effect is 0 pp for moderate and −100 pp for strong. Both sample SDs are 0; the respective ranges are `[0, 0]` and `[−100, −100]` pp. These describe five fixed fits, not a population of models or 150 independent environments. The paired intervals are score intervals, not exact intervals, and are not multiplicity-adjusted.

The all-five endpoint conclusion uses every prespecified checkpoint and signed effect; it does not introduce a majority-vote rule or select a favourable fit. The earlier [one-checkpoint Phase-5 study](vla-closed-loop-contrast.md) used different environment seeds, 9101–9130, and had clean success 29/30 versus strong 0/30 for checkpoint 2026. Its 29 additional failures must not be rewritten as 30. In the present fresh 12001–12030 block, clean succeeds on every matched seed for every checkpoint, so each strong comparison has 30 clean-only successes.

## Replicated endpoint, different authorization errors

Every strong variant records 30/30 gate-rejection episodes and 0/30 task successes; each clean and moderate variant records zero gate rejections. First rejection is the expected authorization boundary, not an executed phase after the veto.

| Checkpoint | First rejected boundary: episodes | Illegal prediction at that boundary | Legal phase IDs at that boundary |
| --- | --- | --- | --- |
| 42 | 1: 26; 3: 4 | 6 in all 30 episodes | Boundary 1: `{1}`; boundary 3: `{2,3}` |
| 123 | 4: 30 | 6 in all 30 episodes | `{3,4}` |
| 2026 | 4: 30 | 2 in all 30 episodes | `{3,4}` |
| 3407 | 4: 30 | 2 in all 30 episodes | `{3,4}` |
| 7777 | 4: 30 | 2 in 29 episodes; 1 in one episode | `{3,4}` |

Checkpoint 2026 reproduces the earlier phase-4/phase-2 rejection pattern, and checkpoint 3407 exhibits that same pattern. Checkpoint 7777 also produces an illegally lagging phase label at boundary 4, but its exact predicted class differs in one episode. Checkpoints 42 and 123 instead make illegal forward-phase predictions. Therefore, **the replicated finding is strong-contrast authorization failure and task-success loss, not one universal stale-phase error**. The sequences for checkpoints 2026 and 3407 are `1,1,2,2`: these are lagging/stalled classifier labels, not a temporal decrease in predicted labels or a physical robot rollback. Checkpoint 7777 has that sequence in 29 episodes and `1,1,2,1` at seed 12028. These mechanism differences are descriptive; no between-checkpoint heterogeneity test was introduced.

For checkpoint 42, boundary 3 is observed in only four strong episodes; its four rejections must not be reported as a 4/30 conditional boundary rejection rate. The boundary-conditional denominator is four, while the episode-level first-boundary distribution uses 30. Decisions and physical transitions after a veto remain UNOBSERVED. The saved terminal evaluator records describe the actual stopped state, not hypothetical execution of an unobserved suffix. The hybrid system retains learned progress/skill authorization, a validated DAG, deterministic camera-guided manipulation, verification, bounded recovery, and independent physical scoring as separate components.

## Registered secondary findings and limits

The same-checkpoint offline strong-contrast accuracies are 52.777778% (42), 63.690476% (123), 80.376984% (2026), 48.640873% (3407), and 56.041667% (7777), while each checkpoint has 0/30 strong closed-loop successes. The saved join validates identical checkpoint hashes and 10,080 offline records from 24 represented trajectories per checkpoint. This descriptive contrast supports the limited observation that these aggregate offline accuracies did not ensure reliable authorization at reached closed-loop boundaries. It is not an offline–online correlation, a calibrated reliability mapping, or a causal model of accuracy and task success; the offline and online populations differ.

Every clean and moderate checkpoint-condition records 35 bounded recovery attempts across its 30 episodes; every strong variant records zero. Earlier stopping does not demonstrate more efficient recovery or removal of later physical failure. Exact recovery counts, failure reasons, terminal physical evaluator records, executed-phase masks, eligible-versus-completed-progress acceptance, and expected-row/predicted-column class tables remain in the registered secondary export. No new secondary significance family was computed.

The contrast intervention is confined to the task-specific learned gate's observation; it is not a test of corruption in the deterministic controller's own camera pipeline, end-to-end learned motor control, general-purpose VLM capability, other tasks, or hardware robustness. This study does not demonstrate a clean task-success benefit from the learned gate or useful rejection of an actually invalid physical state.

## Amendment and missingness disclosure

V4/V5 introduced a **post-interruption, estimand-specific completeness amendment after 208 completions and before the remaining 271 executions**. It must not be described as the original preregistration. The original assigned population remains 480. No cell was rerun, replaced, redrawn, or imputed.

The missing seed-12014 shared ungated reference remains `UNAVAILABLE_BOUND_SECONDARY_ORPHAN`, with control-dependent checks reported as `passed: null`, never true. All 15 gated initializations at that seed and the required same-model clean/contrast integrity checks are retained. The complete gated primary comparisons do not use ungated outcomes; this preserves their registered 30-seed estimand but does not restore the incomplete 29/30 ungated diagnostic. No available-case ungated inferential comparison or fabricated 30-control outcome table was created. Historical raw flags and incompatible canonical result files were preserved unchanged.

## Evidence package and stop boundary

- [Final result report](vla-five-checkpoint-contrast-recovered-final.md)
- [Admitted study records](../../artifacts/research/vla_five_checkpoint_contrast_recovered_final_study.json)
- [Unchanged frozen-adapter analysis](../../artifacts/research/vla_five_checkpoint_contrast_recovered_final_analysis.json)
- [Unchanged frozen-adapter publication data](../../artifacts/research/vla_five_checkpoint_contrast_recovered_final_publication_data.json)
- [Registered secondary projections and offline join](../../artifacts/research/vla_five_checkpoint_contrast_recovered_final_secondary.json)
- [Input/output provenance inventory](../../artifacts/research/vla_five_checkpoint_contrast_recovered_final_provenance.json)
- [Exporter self-audit](../../artifacts/research/vla_five_checkpoint_contrast_recovered_final_audit.json)
- [Actual launcher and terminal record](../../artifacts/research/vla_five_checkpoint_contrast_recovered_final_launcher_record.json)

This interpretation adds no experiment, estimator, statistical family, or manuscript revision. Experiment C was not started. Publication of the evidence package is followed by a stop for scientific review, not automatic further execution.
