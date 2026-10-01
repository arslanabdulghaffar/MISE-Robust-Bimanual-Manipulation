# Paired binary effect uncertainty: frozen implementation method

Prepared before Experiment B outcomes, 2026-10-01. This method implements the
Tango paired-score interval already specified in the five-checkpoint contrast
draft; it does not select an interval after inspecting those outcomes. Only
published reference values and synthetic counts were used during validation.

## Estimand and API

`scripts/paired_binary_uncertainty.py` is pure standard-library Python: no file
I/O, model imports, simulator calls, sampling, or training. Construct
`PairedTable(both_success, reference_only, candidate_only, neither_success)`.
With total `n`, `b=reference_only`, and `c=candidate_only`, the risk difference
is **candidate minus reference**, `(c-b)/n`. For Experiment B, reference is
clean and candidate is moderate or strong contrast. A negative value therefore
indicates lower physical success under contrast.

`tango_score_interval(table, confidence_level=0.95)` returns two limits in
proportion units; `paired_binary_summary` additionally provides percentage-point
estimates/limits, all four counts, `n_pairs`, and explicit method labels.
`exact_mcnemar_p(b,c)` and `holm_adjust(pvalues)` are separate utilities.
Callers must verify matched unique environment IDs and complete pairing; counts
alone cannot establish pairing or population completeness. No five-model
pooling, cluster independence assumption, or missing-data imputation is added.

## Verified interval definition

For null difference `δ`, let `A=2n`, `B=−b−c+(2n−c+b)δ`,
`C=−bδ(1−δ)`, and `q=(sqrt(B²−4AC)−B)/(2A)`. The signed statistic is
`Z(δ)=(c−b−nδ)/sqrt(n[2q+δ(1−δ)])`. Invert `|Z(δ)|≤z_(1−α/2)`.
This is an approximate score interval, **not an exact confidence interval**.
These equations re-express Tango's equations (24)–(26) and (33) under our
arm orientation. With no discordant pairs, equation (34) gives
`[−z²/(n+z²), +z²/(n+z²)]`, not `[0,0]`.
[Tango (1998), *Statistics in Medicine* 17:891–908, original paper](https://www.eiti.uottawa.ca/~nat/Courses/csi5388/Tango.paired.pdf).

Implementation details are fixed independently of study outcomes: normalize
polynomial coefficients by `n`; reflect negative null differences by exchanging
arms; rationalize the positive quadratic root when subtraction would cancel;
use deterministic bracketed bisection, absolute bracket tolerance `1e-13`, at
most 80 iterations. The mathematical boundaries −1 and +1 are retained when
all discordances have the corresponding direction. A zero-pair table is
rejected as no observed population, rather than generating a result. There are
no pseudocounts, continuity corrections, marginal-Wilson subtraction, fallback
estimators, or bootstrap intervals.

## Exact test and multiplicity

The exact two-sided McNemar p value is
`min(1, 2*sum_{k=0}^{min(b,c)} choose(b+c,k)/2^(b+c))`; it is 1 when
`b+c=0`. Integer coefficients are accumulated before conversion to a floating
probability. This agrees with the exact-binomial branch of the
[statsmodels implementation](https://www.statsmodels.org/stable/_modules/statsmodels/stats/contingency_tables.html#mcnemar).
It is not the approximate score test inverted for the effect interval, so their
nominal decisions need not agree in a discrete small sample.

For the complete predeclared Experiment B family of ten p values, sort ascending
and use `p_adjusted(i)=min(1,max_{j≤i}((m−j+1)*p_sorted(j)))`, then restore
the input order. Retain null/zero-discordance comparisons in `m=10`; do not
adjust selected significant comparisons only. Holm's step-down rule does not
require independent comparisons, which matters when environmental blocks and
clean outcomes are shared.
[Holm (1979), *Scandinavian Journal of Statistics* 6:65–70, original paper](https://www.ime.usp.br/~abe/lista/pdf4R8xPVzCnX.pdf),
[R's official p.adjust documentation](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html).

The 95% Tango intervals are **nominal per-comparison intervals, not simultaneous
familywise intervals**. Holm adjustment applies to the ten exact test p values,
not to these interval endpoints. Historical saved-data intervals remain
explicitly retrospective/exploratory. No nonsignificant result, identical
observed outcome vector, or interval containing zero establishes equivalence
or noninferiority; no equivalence margin or such test is introduced.

## Validation contract

`tests/test_paired_binary_uncertainty.py` checks nine rounded 90% intervals in
Tango Table I, the 95% example in §6.2, the §6.1 score and lower limit, and
the zero-discordance equation. Published rounded endpoints use tolerance
`0.00051`, rather than claiming unavailable extra published precision.
[Original numerical reference cases](https://www.eiti.uottawa.ca/~nat/Courses/csi5388/Tango.paired.pdf).

Independent synthetic checks optimize the constrained multinomial likelihood
numerically without using the quadratic formula. Exhaustive small discordance
tables test score-root residuals, arm-reversal symmetry, bounds, and estimate
containment. Additional checks cover confidence-level nesting, all-one-direction
discordance, both-success versus neither-success agreement, exact binomial
enumeration, Holm ties/order/all-ten-null families, and strict input validation.
These are numerical implementation checks, not new research experiments,
empirical coverage studies, or a guarantee of exact finite-sample coverage.

Run only the pure tests with:

```sh
python3 -m unittest discover -s tests -p test_paired_binary_uncertainty.py -v
```
