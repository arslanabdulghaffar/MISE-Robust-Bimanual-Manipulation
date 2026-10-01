"""Pure paired-binary uncertainty; no data I/O, model imports, or execution.

Direction is always candidate minus reference. The nominal score interval is
Tango (1998), equations (24)--(26), (33), and (34), not an exact interval.
See docs/research/paired-binary-interval-method.md for derivation and sources.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from numbers import Integral, Real
from statistics import NormalDist
from typing import Sequence


TABLE_ORDER = ("both_success", "reference_only", "candidate_only", "neither_success")
INTERVAL_METHOD = "Tango1998_paired_score_by_test_inversion"
INVERSION_ABSOLUTE_TOLERANCE = 1e-13
INVERSION_MAX_ITERATIONS = 80


def _count(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, Integral) or value < 0:
        raise ValueError(f"{name} must be a nonnegative integer, not a boolean")
    return int(value)


def _probability(value: float, name: str, *, open_interval: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a finite real probability")
    value = float(value)
    valid = 0.0 < value < 1.0 if open_interval else 0.0 <= value <= 1.0
    if not math.isfinite(value) or not valid:
        raise ValueError(f"{name} is outside its probability range")
    return value


@dataclass(frozen=True)
class PairedTable:
    """One matched population, ordered as both/reference-only/candidate-only/neither.

    A caller must check unique matched unit IDs and complete population coverage
    before constructing this table. No model or episode independence is inferred.
    """

    both_success: int
    reference_only: int
    candidate_only: int
    neither_success: int

    def __post_init__(self) -> None:
        for name in TABLE_ORDER:
            object.__setattr__(self, name, _count(getattr(self, name), name))
        if self.n_pairs == 0:
            raise ValueError("at least one observed matched pair is required")

    @property
    def n_pairs(self) -> int:
        return sum(getattr(self, name) for name in TABLE_ORDER)

    @property
    def estimate(self) -> float:
        return (self.candidate_only - self.reference_only) / self.n_pairs

    def reversed(self) -> PairedTable:
        return PairedTable(self.both_success, self.candidate_only,
                           self.reference_only, self.neither_success)


def tango_score(table: PairedTable, delta: float) -> float:
    """Signed score for candidate-minus-reference null difference ``delta``.

    Swapping arms handles negative null differences by exact antisymmetry.
    This allows a cancellation-resistant positive-root calculation and a
    nonnegative variance expression. No continuity correction is introduced.
    At a deterministic matching boundary the score is its limiting value zero;
    an incompatible null endpoint has signed infinite score.
    """
    if not isinstance(table, PairedTable):
        raise TypeError("table must be a PairedTable")
    if isinstance(delta, bool) or not isinstance(delta, Real):
        raise ValueError("delta must be finite and between -1 and 1")
    delta = float(delta)
    if not math.isfinite(delta) or not -1.0 <= delta <= 1.0:
        raise ValueError("delta must be finite and between -1 and 1")
    if delta < 0.0:
        return -tango_score(table.reversed(), -delta)

    n = table.n_pairs
    if delta == 1.0:
        return 0.0 if table.candidate_only == n else -math.inf
    discordance = (table.reference_only + table.candidate_only) / n
    # Original equations (25)--(26), with arm labels matched to this API,
    # null difference delta rather than the paper's equivalence margin, and
    # polynomial coefficients divided by n: 2*q^2 + B*q + C = 0.
    coefficient_b = -discordance + (2.0 - table.estimate) * delta
    coefficient_c = -(table.reference_only / n) * delta * (1.0 - delta)
    discriminant_root = math.sqrt(coefficient_b**2 - 8.0 * coefficient_c)
    if coefficient_b >= 0.0:
        denominator = coefficient_b + discriminant_root
        q_reference_only = (-2.0 * coefficient_c / denominator
                            if denominator > 0.0 else 0.0)
    else:
        q_reference_only = (discriminant_root - coefficient_b) / 4.0
    variance = 2.0 * q_reference_only + delta * (1.0 - delta)
    if variance == 0.0:
        # Here delta == 0 and both observed discordant counts are zero.
        return 0.0
    return (table.estimate - delta) * math.sqrt(n) / math.sqrt(variance)


def tango_score_interval(table: PairedTable,
                         confidence_level: float = 0.95) -> tuple[float, float]:
    """Return nominal unadjusted two-sided paired-score limits in proportions.

    The confidence set inverts |score(delta)| <= z_(1-alpha/2). Bracketed
    bisection is deterministic; no bootstrap, Wald fallback, pseudocount,
    marginal-interval subtraction, or outcome-selected method is used.
    """
    if not isinstance(table, PairedTable):
        raise TypeError("table must be a PairedTable")
    level = _probability(confidence_level, "confidence_level", open_interval=True)
    # The lower-tail expression avoids rounding 1-alpha/2 to exactly one.
    z = -NormalDist().inv_cdf((1.0 - level) / 2.0)
    if table.reference_only + table.candidate_only == 0:
        # Tango equation (34), including all-success or all-failure agreement.
        radius = z * z / (table.n_pairs + z * z)
        return -radius, radius

    estimate = table.estimate
    if estimate == -1.0:
        lower = -1.0
    else:
        outside, inside = -1.0, estimate
        for _ in range(INVERSION_MAX_ITERATIONS):
            midpoint = (outside + inside) / 2.0
            if tango_score(table, midpoint) > z:
                outside = midpoint
            else:
                inside = midpoint
            if inside - outside <= INVERSION_ABSOLUTE_TOLERANCE:
                break
        else:
            raise ArithmeticError("lower Tango endpoint did not converge")
        lower = (outside + inside) / 2.0

    if estimate == 1.0:
        upper = 1.0
    else:
        inside, outside = estimate, 1.0
        for _ in range(INVERSION_MAX_ITERATIONS):
            midpoint = (inside + outside) / 2.0
            if tango_score(table, midpoint) < -z:
                outside = midpoint
            else:
                inside = midpoint
            if outside - inside <= INVERSION_ABSOLUTE_TOLERANCE:
                break
        else:
            raise ArithmeticError("upper Tango endpoint did not converge")
        upper = (inside + outside) / 2.0
    return lower, upper


def exact_mcnemar_p(reference_only: int, candidate_only: int) -> float:
    """Two-sided exact conditional binomial p, twice smaller tail capped at 1.

    Integer binomial coefficients are accumulated exactly before float division.
    This tests zero marginal difference; it is not the score test whose inversion
    defines the Tango confidence interval. Zero discordance returns one.
    """
    b = _count(reference_only, "reference_only")
    c = _count(candidate_only, "candidate_only")
    discordant = b + c
    if discordant == 0:
        return 1.0
    coefficient = cumulative = 1
    for k in range(1, min(b, c) + 1):
        coefficient = coefficient * (discordant - k + 1) // k
        cumulative += coefficient
    return min(1.0, (2 * cumulative) / (1 << discordant))


def holm_adjust(pvalues: Sequence[float]) -> list[float]:
    """Holm step-down adjusted p values, retaining the supplied family order.

    The caller supplies the complete predeclared family, including p=1 cases.
    Missing, nonfinite, or empty inputs are errors; no family is silently shrunk.
    """
    values = [_probability(p, "pvalue") for p in pvalues]
    if not values:
        raise ValueError("Holm adjustment requires the complete nonempty family")
    adjusted = [0.0] * len(values)
    running_maximum = 0.0
    for rank, index in enumerate(sorted(range(len(values)), key=values.__getitem__)):
        running_maximum = max(running_maximum, (len(values) - rank) * values[index])
        adjusted[index] = min(1.0, running_maximum)
    return adjusted


def paired_binary_summary(table: PairedTable,
                          confidence_level: float = 0.95) -> dict:
    """JSON-safe uncertainty summary; units/direction and method labels explicit."""
    lower, upper = tango_score_interval(table, confidence_level)
    discordant = table.reference_only + table.candidate_only
    return {
        "schema_version": "mise.paired-binary-uncertainty.v1",
        "paired_table": asdict(table),
        "paired_table_order": list(TABLE_ORDER),
        "n_pairs": table.n_pairs,
        "effect_direction": "candidate_minus_reference",
        "estimate": table.estimate,
        "estimate_percentage_points": 100.0 * table.estimate,
        "confidence_level": float(confidence_level),
        "confidence_interval": [lower, upper],
        "confidence_interval_percentage_points": [100.0 * lower, 100.0 * upper],
        "interval_method": INTERVAL_METHOD,
        "interval_is_exact": False,
        "interval_multiplicity_adjusted": False,
        "exact_mcnemar_p": exact_mcnemar_p(table.reference_only, table.candidate_only),
        "discordant_pairs": discordant,
        "zero_discordance": discordant == 0,
        "equivalence_or_noninferiority_established": False,
    }
