# Useful-veto statistical commissioning: synthetic validation only

Baseline: `ce3fbcf` ("Plan major scientific revision from independent review").
This document freezes the analysis implementation for design review, **not study execution**. No study-seed simulation, model inference, training, efficacy observations, or old research-artifact changes were used. Synthetic fixtures use arbitrary identifiers 1–4; these are not environment runs. Passing these tests does not establish physical intervention yield or overall readiness to preregister.

Implementation: [useful_veto_analysis.py](../../scripts/useful_veto_analysis.py).
Tests: [test_useful_veto_analysis.py](../../tests/test_useful_veto_analysis.py).
Machine-readable validation record: [useful_veto_statistics_validation.json](../../artifacts/research/useful_veto_statistics_validation.json).

## Interface and unit of analysis

`Design(source_seeds, model_ids)` declares the complete assigned source population and comparator panel, boundaries `(3, 5)`, and assignments `("equal_duration_sham", "physical_disturbance")`. Source identifiers are integers; named comparator identifiers distinguish trained checkpoints and controls. `always_continue` is the schedule control. `deterministic_drawer` is the existing camera-based drawer rule reapplied at boundary 3; it is structurally not applicable at boundary 5. Privileged validity cannot replace that unavailable comparator.

Each input record is one physical state with keys `source_seed`, `boundary`, `condition`, `ground_truth`, `observability`, and `decisions`. A single independently assigned truth label is shared by every model decision on that state. An example synthetic schema is:

```json
{
  "source_seed": 1,
  "boundary": 3,
  "condition": "equal_duration_sham",
  "ground_truth": "valid",
  "observability": "not_applicable",
  "decisions": {
    "vla_42": {"status": "observed", "accepted": true},
    "always_continue": {"status": "observed", "accepted": true}
  }
}
```

The adapter from the physical harness is not permitted to derive validity from assignment, completed IDs, prediction, or eventual outcome. This statistics module validates accounting and typed categories; it does not certify the source physical predicates, pixel identity, independent blinding, or simulator restoration. Those require the separate commissioning audit and provenance records.

Accepted physical categories are `valid`; `invalid_target_loss`, `invalid_preexisting`, `invalid_mixed`, `history_only_invalid`; and non-evaluable `indeterminate`, `boundary_unreached`, `harness_integrity_failure`. Non-evaluable states require a reason. Absent assigned records are counted separately as `missing_record`, never silently converted to one of these categories. Assignment is never a truth label: a sham can be invalid and a disturbance can remain valid. The generation report retains the denominator of every assigned source for each boundary/assignment.

Blinded observability categories are `clearly_visible_invalidity`, `partially_visible_or_occluded`, `history_dependent_not_recoverable_from_one_image`, `indeterminate`, and `not_applicable` (for example, no invalidity on a valid state). A history-only invalid state cannot be labeled clearly visible invalidity. Physical-fault type and observability are separate reporting axes; neither excludes a difficult state from the primary evaluable population.

Decisions have either `status: observed` and a Boolean `accepted`, or `status: missing` and a reason without an acceptance value. A missing comparator key also means missing decision. Only `deterministic_drawer` at boundary 5 may use `status: not_applicable`. Non-evaluable physical rows cannot contribute observed decisions to classifier metrics. Duplicate physical units, unassigned source/boundary/condition, unknown truth/comparator categories, integer-as-Boolean acceptance, and an always-continue veto are errors.

## Frozen scoring

`score_dataset(records, design, panel, control="always_continue")` returns accounting, per-comparator/per-boundary confusion matrices, rates, fault/visibility/assignment strata, paired decision tables, the fixed-model panel summary, and the primary paired difference. It requires a separately declared, unique finite model panel and control.

The positive class is **invalid continuation** and the positive prediction is **rejection**:

| Physical truth | Accept | Reject |
|---|---|---|
| Valid | True accept | False veto |
| Invalid | Inappropriate continuation | Correct rejection |

Specificity is valid-state acceptance; sensitivity is invalid-state rejection. Balanced monitoring accuracy is their arithmetic mean. Both class denominators are explicit, as are the unique contributing source-cluster counts. Equal-weight averaging of boundary 3 and boundary 5 balanced accuracies defines the boundary macro; neither pooling states nor weighting by the number of generated states replaces that endpoint. If either boundary lacks either class, the two-boundary endpoint is undefined; it is not averaged over the remaining boundary. The boundary-3 deterministic comparator has no two-boundary macro and is compared only on the common boundary.

All five frozen multimodal scores are reported individually. Their equal-weight mean is a finite fixed-panel estimand; sample standard deviation and range describe fitted-model variation. The implementation does not treat five trained models as five additional source populations or select a best model. If one required model endpoint is undefined, the fixed-panel mean is undefined. The primary contrast is the paired finite-panel macro minus the always-continue macro on the shared states. With both truth classes observed, the always-continue balanced score is algebraically 0.5, not evidence of monitoring capability.

Missing required predictions are neither vetoes nor successes. Per-class strict rates are undefined if that class has missing predictions, and a resulting incomplete boundary/panel endpoint is undefined. Clearly labeled available-case rates are secondary diagnostics. Identification bounds assign missing decisions their two extreme possibilities while keeping the known physical-class denominator fixed; they do **not** resolve unknown physical truth. Missing physical records block the primary macro and bootstrap until accounted for. Explicit unreached or indeterminate records remain in assigned-source accounting but not valid/invalid confusion denominators. Paired decision tables disclose missing model/control decisions rather than treating unmatched observations as a pair.

## Frozen uncertainty policy

`bootstrap_intervals(records, design, panel, control="always_continue")` uses **10,000** source-cluster draws, pseudo-random seed **271828**, and **95%** percentile intervals with linear quantile interpolation. Every draw samples the full assigned source list with replacement, including sources whose boundaries are unreached. A sampled source carries all boundaries, both assignments, physical labels, observability, and every comparator decision together. No independent state, branch, boundary, or model-seed resampling is used. Per-class rates, per-boundary balanced scores, macros, and paired model/control differences use those same draws. The primary finite-panel contrast is recomputed inside each joint draw.

If any bootstrap replicate has an undefined statistic (for example, a missing class after source resampling), the corresponding interval is **withheld**. The number of defined and undefined replicates is reported. Replicates are never discarded, imputed, or retried until favorable support appears. No data-dependent method switch is permitted. If every defined replicate has the same value, empirical percentiles are retained but the population confidence interval is **withheld for zero empirical variation**. A perfect finite sample is not presented with a misleading zero-width population interval; structural constants may instead be explained algebraically. Fewer than two assigned sources cannot support a cluster interval. All undefined outputs serialize as JSON `null`, never NaN or infinity.

These are predeclared descriptive uncertainty procedures, not a guarantee of nominal finite-sample coverage under sparse class support. A later request to use a different interval would require a documented amendment; this commissioning phase does not inspect outcomes to choose methods. No confirmatory significance test or favorable effect-size assumption is introduced.

## Outcome-free sample-size and precision check

The planned maximum is 50 source trajectories × 2 boundaries × 2 conditions = 200 physical states. There are **at most 50 independent source clusters**, not 200 independent observations or 1,000 independent observations after five-checkpoint evaluation. Even the nominal one-valid/one-invalid pairing is a design goal, not an outcome to assume. Achieved per-class unique-source support, missingness, preexisting faults, and isolated-loss generation yield must be reported.

The CLI `python3 scripts/useful_veto_analysis.py --design-precision` calculates the following design-only envelope without reading results. For each candidate support `n`, it enumerates all possible event counts `0..n`; the maximum Wilson interval width is thus not selected using a favorable monitoring effect. The final column is the Wilson upper bound **if** zero events were observed, a prospective illustration, not a claim about observed false vetoes.

| Qualifying source clusters per boundary/intended class | Fraction of 50 assigned | Maximum two-sided 95% Wilson width | Upper bound if zero events |
|---|---|---|---|
| 50 | 100% | 26.71 pp | 7.13% |
| 40 | 80% | 29.60 pp | 8.76% |
| 30 | 60% | 33.69 pp | 11.35% |
| 25 | 50% | 36.47 pp | 13.32% |
| 20 | 40% | 40.14 pp | 16.11% |
| 10 | 20% | 52.68 pp | 27.75% |

These envelopes assume independent binomial observations within a class and boundary. They are **planning illustrations only**, not confidence intervals for pooled states, the nonlinear class-balanced macro, or paired clustered contrasts. At nominal support, the widest marginal interval is about ±13.36 pp; ten clusters provide about ±26.34 pp. Unknown within-source boundary/branch covariance prevents a justified division by √2 or √4; five fixed models do not confer a √5 reduction in environmental uncertainty.

For scale only, a source-level paired score difference bounded in [−1, 1] has variance at most 1. The normal-approximation expression `1.96/sqrt(n)` is 27.72 pp at `n=50` and 61.98 pp at `n=10`. This is a worst-variance scale diagnostic, **not** a valid finite-sample confidence interval, a power calculation, or an asserted variance of the class-balanced endpoint when actual class support differs across sources. The actual planned interval remains the joint source bootstrap.

Decision: 50 sources define a bounded descriptive first study, not guaranteed precision for a small improvement or a strict false-veto requirement. A practical false-veto tolerance and acceptable generation support must be reviewed before execution. Materially poor commissioning yield must be disclosed before study authorization; do not replace study seeds, collect until success, or silently expand the denominator. Missing a class at either boundary makes the primary scientific question unsupported, not negative efficacy.

## Validation evidence and commands

`python3 -m unittest discover -s tests -p test_useful_veto_analysis.py -v` passed **25 synthetic tests**. Coverage includes exact pair accounting; all four confusion cells; wrong/missing/unknown categories; missing decision bounds; source-level support; distinct unreached/indeterminate/integrity/missing outcomes; validity independent of assignment and downstream success; absent-class macro failure; finite-panel aggregation; identical-model non-inflation; joint cluster resampling; retention of all-unreached clusters; percentile interpolation; undefined and zero-variation interval policies; reproducibility; finite JSON; and the outcome-free precision calculation.

This evidence establishes only tested software behavior on synthetic inputs. It does not establish calibrated study intervals, meaningful intervention yield, a useful learned veto, or that the harness is scientifically ready to execute the study.
