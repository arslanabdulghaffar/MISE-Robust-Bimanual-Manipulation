# Experiment B — orphan-aware structural recovery V4 review

**AUTHOR REVIEW ONLY. No study execution or scientific analysis is authorized.**

The [current approval](experiment-b-recovery-v4-author-approval.txt) permits a
structural completeness design, an outcome-blind loader/reconciler, and pure
synthetic tests. Local HEAD and private `research/main` were both
`9f89e84aad97af243644e86243f7c69f169593dc` before this phase. V1, V2, V3, the
interruption archive, and every existing scientific artifact remain unchanged.

## Protocol-only structural finding

Before creating or changing a file, the original frozen protocol was read and
its structural assertions were verified. Its SHA256 remains
`f4e3d996d1e1ff29682885ec3d74204e630650b3e9a02ca6c0fdc6ad44958af2`.
No current scientific outcome or prediction value was inspected to make this
decision. The relevant fields are in
[the original protocol](../../eval/research/vla_five_checkpoint_contrast_protocol_final.yaml):

| Protocol field | Registered requirement |
| --- | --- |
| `population.factorial_episodes` | 450 gated assignments: five checkpoints × three conditions × 30 seeds |
| `population.shared_ungated_episodes` | 30 shared ungated assignments, reused across models |
| `statistics.planned_primary_family` | Ten within-model clean-versus-moderate/strong contrasts |
| `statistics.paired_effect_sign` | Contrast minus clean, in percentage points |
| `statistics.test` | Exact two-sided McNemar; twice the smaller binomial tail, capped at 1 |
| `statistics.paired_effect_interval` | Nominal 95% Tango paired-score risk-difference interval by inversion; not an exact or multiplicity-adjusted interval |
| `statistics.multiplicity` | Holm correction across all ten primary comparisons; report raw and adjusted values |
| `statistics.shared_ungated_comparisons` | Matched descriptive diagnostics, outside the primary family |
| `statistics.across_model_summary` | Each frozen model first; equal-weight mean, sample SD, and range as finite-panel descriptive summaries |

Thus the ungated control is secondary **for the registered statistical family**.
It is not an operand of any of the ten primary paired tables. However, it also
supports physical/controller integrity comparisons; its loss is not merely a
table-formatting issue. That distinction is retained below.

The original operational contract withheld complete-study analysis for an
incomplete population. V2 and V3 implemented an all-480-complete gate. V4 proposes
an explicit amendment to that gate; it does not claim that the old gate already
allowed a 479-observation analysis.

## Immutable population and identity-only accounting

| Population | Assigned | Completed now | Permanent orphan | Unstarted |
| --- | ---: | ---: | ---: | ---: |
| Gated factorial | 450 | 195 | 0 | 255 |
| Shared ungated diagnostic | 30 | 13 | 1 | 16 |
| Entire study | 480 | 208 | 1 | 271 |

These are identity/completeness counts, not success rates or outcome summaries.
The permanent orphan remains `seed_12014_ungated`, with status
`CLAIMED_INCOMPLETE`, unknown termination cause, and no exit or completion
record. It cannot be rerun, replaced, imputed, promoted to complete, or returned
to the unstarted queue. The maximum eventual observable population is 479
completions plus this orphan; the assigned population remains **480**.

The [208-cell manifest](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2_completed_manifest.json)
and [271-cell queue](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2_unstarted_queue.json)
remain byte-identical. The queue starts at `seed_12014_model_42_clean` and ends
at `seed_12030_model_7777_strong`, in original assignment order. It contains all
15 gated assignments at seed 12014 and never contains the orphan.

## Proposed estimand-specific eligibility

Primary W9 eligibility requires **all 450 original gated assignments COMPLETE
and valid integrity evidence for every required gated check**. Each of the
ten contrasts must contain exactly the original 30 matched seeds
`12001..12030`, including seed 12014. If any gated assignment is incomplete,
replaced, duplicated, or lacks valid required evidence, primary analysis is
blocked. A 29-pair gated contrast is never accepted.

This is not an available-case primary estimator: no primary assignment is
dropped, no primary denominator is reduced, no success outcome is imputed, and
no alternate seed is used. The endpoint, contrast directions, ten-test Holm
family, exact McNemar test, nominal Tango interval, checkpoint panel, reporting
rules, and finite-panel summary remain unchanged. The scientific question
remains replication of the earlier one-checkpoint gate-only contrast failure
across the five frozen checkpoints on fresh matched environments.

Eligibility is distinct from permission. The
[V4 amendment](../../eval/research/vla_five_checkpoint_contrast_recovery_amendment_v4.yaml)
remains `DRAFT_NOT_EXECUTION_READY` with `execution_authorized: false`.
Neither structural eligibility in a synthetic fixture nor this commit permits
study execution or numerical analysis.

## Integrity boundary: unavailable is not passing

The original protocol required matched initialization across all 16 variants,
shared-control render prefixes, same-model clean/contrast action/physics/image
prefixes, and complete-execution comparison against ungated for nonrejected
gated runs. A nonexistent seed-12014 ungated record cannot satisfy the
control-dependent portions of that contract.

V4 therefore preserves an explicit, narrowly bound reference gap for the 15
gated assignments at seed 12014. Their shared-ungated comparison is
**UNAVAILABLE**, with `passed: null`, not `true`. A complete-execution comparison
that would require that control is likewise unavailable when applicable. The
current assignments are unstarted, so these are prospective reference-
availability declarations, not claims that checks were executed.

All applicable intrinsic gated checks remain required: frozen source/scene/
checkpoint identity, valid original endpoint and authorization semantics,
gate-image isolation, exact traces and hashes, direct-write constraints,
prediction-journal consistency, and actual claim/completion/worker lifecycle
provenance. Every required same-model clean/contrast comparison remains
mandatory. Matched initialization across all 15 gated assignments at seed 12014
also remains required, including equality across the five clean-model runs;
five independently matched within-model groups are insufficient. All
shared-control comparisons for which the registered control is
available retain their original exact requirements. A genuine mismatch is not
normalized away, waived, or repaired. Missing references at other identities do
not silently receive this orphan-specific exception.

This dependency-specific applicability rule must be visible in author review
and eventual reporting. It is **not** a claim that every original 480-cell
cross-control integrity check passed. It changes no comparator, numeric
tolerance, state value, endpoint, or primary contrast when the required
operands exist. No ungated outcome, matching control, or successful comparison
is fabricated.

## Secondary ungated reporting

The ungated diagnostic remains 30 assigned, at most 29 observed, and one
permanently missing. A final accounting must say **29 observed / 30 assigned**
if all remaining ungated assignments complete; that state is not a complete
control population. The current count is only 13 observed / 30 assigned.

The conservative V4 policy withholds the original complete matched-ungated
transition/effect tables. It does not introduce an inferential available-case
comparison or use ungated missingness to alter the primary W9 family. Only
completion/missingness accounting is provided in this structural phase. Any
later observed-only descriptive output must label both denominators and obtain
the appropriate approved reporting implementation; no such table is computed
here.

Source inspection confirms that the old `analyze_rows()` requires all 480 rows,
and its ungated summary assumes denominator 30. It must not be invoked on 479
rows or adapted by silently treating 29 controls as 30. Later separately
authorized numerical integration must preserve the original frozen primary
functions and exact 30-seed pairing, while keeping secondary outputs separate.

## Implementation and pure verification

The new
[structural reconciler](../../scripts/reconcile_vla_five_checkpoint_contrast_recovery_v4.py)
provides outcome-blind historical evidence loading, full 480-assignment
accounting, the narrowly bound orphan exception, ten exact pairing manifests,
and a prospective gated-completeness decision. The current loader uses the
committed completion manifest and prior integrity audit as pinned historical
proof, rehashing result/journal bytes without decoding their scientific values.
It does not run the old final analyzer or create a synthetic terminal record.

Synthetic fixtures are explicitly labeled `SYNTHETIC_ONLY`; their hypothetical
eligibility cannot admit repository data or authorize execution. Unknown future
completion bundles are rejected by the current repository loader. A future
approved source-bound runner/integrity adapter must validate actual claim,
READY, launch, result, completion, journal, exit, child-telemetry, and parent-
validation links, including original row and matched-prefix checks. This
integration is not claimed complete or commissioned by pure tests. No V4
native runner has been implemented or executed in this phase.

The [pure tests](../../tests/test_vla_five_checkpoint_contrast_recovery_v4.py)
cover the requested A–J conditions: fully observed gated factorial with the
bound orphan; any missing gated assignment; wrong orphan identity; fabricated
exit/completion; duplicate or replacement assignment; forbidden 29-pair
denominator; all ten 30-seed pairings; Holm family size ten; and unchanged
historical hashes. These are synthetic structural tests, not scientific
effects or inferential calculations.

All 39 pure tests passed in the final implementation review, including A–J and
negative tests for false integrity attestations, unavailable controls falsely
marked passing, altered checkpoints, contradictory completion states, unknown
future outputs, and synthetic evidence masquerading as historical proof.

Verification records:

- [Protocol/input audit](../../artifacts/research/vla_five_checkpoint_contrast_recovery_v4_input_audit.json)
- [Current structural reconciliation](../../artifacts/research/vla_five_checkpoint_contrast_recovery_v4_structure.json)
- [Pure-test and preservation verification](../../artifacts/research/vla_five_checkpoint_contrast_recovery_v4_verification.json)

## Timing and required paper disclosure

This amendment is designed **after 208 completions were archived and before
any of the remaining 271 assignments are resumed**. It is not an original
pre-data preregistration. Its rationale follows the frozen population,
estimand, test-family structure, and the documented orphan identity. No current
scientific result or prediction values were inspected or used in this phase to
choose the design, gate, method, or queue.

If a later approved primary analysis becomes eligible, the final paper must
explicitly disclose:

1. The original 480 assignments and the permanent seed-12014 ungated orphan,
   unknown cause, absence of retry/replacement/imputation, and actual completion
   counts.
2. The original all-480 operational gate and the post-interruption,
   estimand-specific amendment, including its timing after 208 completions and
   before remaining execution.
3. Complete observation of all 450 original gated assignments, exactly 30
   matched seeds in every one of the ten primary contrasts, and unchanged
   endpoint/statistical methods—if and only if those conditions are later met.
4. The secondary control's explicit observed/assigned denominator, the
   unavailable seed-12014 control-dependent integrity evidence, and withholding
   of claims requiring a complete matched ungated population.
5. That this phase was structural and outcome-blind; it did not establish
   replication, rejection rates, effect sizes, an offline/online relationship,
   or the proposed asymmetry.

No remaining assignment was executed, no model inference or diagnostic
simulation was run, and no current scientific analysis was performed.
Experiment C and manuscript revision remain untouched. **W9 remains unresolved
pending future authorized evidence collection and eligible analysis. STOP for
author review after commit and private-remote verification.**
