"""Published reference cases and synthetic algebraic checks; no study-data I/O."""

import json
import math
from pathlib import Path
from statistics import NormalDist
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from paired_binary_uncertainty import (
    PairedTable, exact_mcnemar_p, holm_adjust, paired_binary_summary,
    tango_score, tango_score_interval,
)


def numerical_profile_score(table, delta):
    """Independent concave multinomial likelihood optimization, no quadratic."""
    def log_likelihood(discordance):
        probabilities = ((discordance + delta) / 2,
                         (discordance - delta) / 2, 1 - discordance)
        counts = (table.candidate_only, table.reference_only,
                  table.both_success + table.neither_success)
        if any(count and probability <= 0 for count, probability in zip(counts, probabilities)):
            return -math.inf
        return sum(count * math.log(probability)
                   for count, probability in zip(counts, probabilities) if count)

    left, right = abs(delta), 1.0
    for _ in range(100):
        x = left + (right - left) / 3
        y = right - (right - left) / 3
        if log_likelihood(x) < log_likelihood(y):
            left = x
        else:
            right = y
    q = max((abs(delta), (left + right) / 2, 1.0), key=log_likelihood)
    return (table.estimate - delta) * math.sqrt(table.n_pairs / (q - delta**2))


class TangoPublishedReferenceTests(unittest.TestCase):
    def test_table_i_nine_rounded_ninety_percent_reference_cases(self):
        # Tango (1998), Table I, p897: original b=0, c=0/1/2. Here the
        # paper's b is candidate_only and its c is reference_only.
        fixtures = {
            (30, 0): (-.083, .083), (30, 1): (-.136, .052),
            (30, 2): (-.183, .022), (50, 0): (-.051, .051),
            (50, 1): (-.085, .032), (50, 2): (-.114, .013),
            (80, 0): (-.033, .033), (80, 1): (-.054, .021),
            (80, 2): (-.073, .009),
        }
        for (n, reference_only), expected in fixtures.items():
            with self.subTest(n=n, reference_only=reference_only):
                result = tango_score_interval(PairedTable(n - reference_only, reference_only, 0, 0), .90)
                for observed, published in zip(result, expected):
                    self.assertAlmostEqual(observed, published, delta=.00051)

    def test_section_six_two_95_percent_reference_interval(self):
        # Published n=32, original b=9,c=3; CI (-.027,.390), estimate .1875.
        table = PairedTable(4, 3, 9, 16)
        self.assertEqual(table.estimate, .1875)
        lower, upper = tango_score_interval(table)
        self.assertAlmostEqual(lower, -.027, delta=.00051)
        self.assertAlmostEqual(upper, .390, delta=.00051)
        self.assertAlmostEqual(tango_score(table, 0), 6 / math.sqrt(12), places=14)

    def test_section_six_one_contact_lens_score_and_lower_limit(self):
        table = PairedTable(43, 1, 0, 0)
        self.assertAlmostEqual(tango_score(table, -.1), 1.709, delta=.00051)
        self.assertAlmostEqual(tango_score_interval(table, .90)[0], -.096, delta=.00051)

    def test_equation_34_zero_discordance_exact_algebra(self):
        for n in (1, 30, 50, 80, 100, 10000):
            for confidence in (.90, .95, .99):
                z = NormalDist().inv_cdf((1 + confidence) / 2)
                radius = z*z / (n + z*z)
                for table in (PairedTable(n, 0, 0, 0), PairedTable(0, 0, 0, n)):
                    lower, upper = tango_score_interval(table, confidence)
                    self.assertAlmostEqual(lower, -radius, places=14)
                    self.assertAlmostEqual(upper, radius, places=14)
                    self.assertLess(lower, 0)
                    self.assertGreater(upper, 0)


class TangoSyntheticTests(unittest.TestCase):
    def test_independent_likelihood_profile_checks_interior_and_boundary(self):
        for counts in ((4, 3, 9, 16), (5, 10, 2, 13), (29, 1, 0, 0), (30, 0, 0, 0)):
            table = PairedTable(*counts)
            for delta in (-.8, -.4, -.01, .01, .35, .8):
                with self.subTest(counts=counts, delta=delta):
                    self.assertAlmostEqual(tango_score(table, delta),
                                           numerical_profile_score(table, delta), delta=2e-6)

    def test_all_small_discordance_tables_inversion_symmetry_and_coverage(self):
        z = NormalDist().inv_cdf(.975)
        for n in range(1, 17):
            for b in range(n + 1):
                for c in range(n - b + 1):
                    table = PairedTable(n - b - c, b, c, 0)
                    lower, upper = tango_score_interval(table)
                    reverse = tango_score_interval(table.reversed())
                    self.assertLessEqual(-1, lower)
                    self.assertLessEqual(lower, table.estimate)
                    self.assertLessEqual(table.estimate, upper)
                    self.assertLessEqual(upper, 1)
                    self.assertAlmostEqual(lower, -reverse[1], places=11)
                    self.assertAlmostEqual(upper, -reverse[0], places=11)
                    if lower > -1:
                        self.assertAlmostEqual(tango_score(table, lower), z, delta=1e-8)
                    if upper < 1:
                        self.assertAlmostEqual(tango_score(table, upper), -z, delta=1e-8)
                    self.assertEqual(lower <= 0 <= upper, abs(tango_score(table, 0)) <= z)

    def test_all_discordance_one_direction_closed_form(self):
        z2 = NormalDist().inv_cdf(.975)**2
        for n in (1, 5, 30, 50):
            lower, upper = tango_score_interval(PairedTable(0, 0, n, 0))
            self.assertAlmostEqual(lower, (n - z2) / (n + z2), places=11)
            self.assertEqual(upper, 1)

    def test_concordant_partition_irrelevant_but_total_n_relevant(self):
        first = tango_score_interval(PairedTable(10, 3, 4, 20))
        self.assertEqual(first, tango_score_interval(PairedTable(30, 3, 4, 0)))
        self.assertNotEqual(first, tango_score_interval(PairedTable(60, 3, 4, 0)))

    def test_confidence_nesting_and_extreme_confidence_finite(self):
        table = PairedTable(20, 6, 2, 2)
        narrow = tango_score_interval(table, .90)
        wide = tango_score_interval(table, .99)
        self.assertLess(wide[0], narrow[0])
        self.assertGreater(wide[1], narrow[1])
        self.assertTrue(all(math.isfinite(x) for x in tango_score_interval(table, math.nextafter(1.0, 0.0))))

    def test_null_endpoint_limits(self):
        self.assertEqual(tango_score(PairedTable(0, 0, 1, 0), 1), 0)
        self.assertEqual(tango_score(PairedTable(0, 1, 0, 0), -1), 0)
        self.assertEqual(tango_score(PairedTable(1, 0, 0, 0), 1), -math.inf)
        self.assertEqual(tango_score(PairedTable(1, 0, 0, 0), -1), math.inf)
        self.assertEqual(tango_score(PairedTable(1, 0, 0, 0), 0), 0)

    def test_counts_and_empty_population_strict(self):
        for invalid in (-1, True, 1.0, "1", None):
            with self.assertRaises(ValueError):
                PairedTable(invalid, 0, 0, 1)
        with self.assertRaises(ValueError):
            PairedTable(0, 0, 0, 0)

    def test_invalid_confidence_and_null_difference(self):
        table = PairedTable(1, 0, 0, 0)
        for invalid in (0, 1, -.1, 1.1, math.nan, math.inf, True, None):
            with self.assertRaises(ValueError):
                tango_score_interval(table, invalid)
        for invalid in (-1.1, 1.1, math.nan, math.inf, True, None):
            with self.assertRaises(ValueError):
                tango_score(table, invalid)

    def test_summary_direction_units_labels_and_json(self):
        result = paired_binary_summary(PairedTable(2, 6, 1, 1))
        self.assertEqual(result["estimate"], -.5)
        self.assertEqual(result["estimate_percentage_points"], -50)
        self.assertEqual(result["n_pairs"], 10)
        self.assertEqual(result["paired_table_order"], ["both_success", "reference_only", "candidate_only", "neither_success"])
        self.assertFalse(result["interval_is_exact"])
        self.assertFalse(result["interval_multiplicity_adjusted"])
        self.assertEqual(result["confidence_interval_percentage_points"], [100*x for x in result["confidence_interval"]])
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_zero_discordance_summary_not_equivalence(self):
        result = paired_binary_summary(PairedTable(47, 0, 0, 3))
        self.assertTrue(result["zero_discordance"])
        self.assertEqual(result["exact_mcnemar_p"], 1)
        self.assertFalse(result["equivalence_or_noninferiority_established"])
        self.assertLess(result["confidence_interval"][0], 0)


class ExactMcNemarTests(unittest.TestCase):
    def test_exact_hand_calculations(self):
        for b, c, expected in ((0, 0, 1), (0, 1, 1), (0, 5, 1/16),
                               (1, 5, 14/64), (3, 9, 598/4096), (8, 8, 1)):
            self.assertEqual(exact_mcnemar_p(b, c), expected)
            self.assertEqual(exact_mcnemar_p(c, b), expected)

    def test_small_enumeration_against_integer_binomial_formula(self):
        for n in range(1, 51):
            for b in range(n + 1):
                expected = min(1, 2 * sum(math.comb(n, k) for k in range(min(b, n-b) + 1)) / 2**n)
                self.assertEqual(exact_mcnemar_p(b, n-b), expected)

    def test_large_balanced_counts_do_not_overflow(self):
        self.assertEqual(exact_mcnemar_p(1000, 1000), 1)

    def test_invalid_counts(self):
        for invalid in (-1, .5, True, None):
            with self.assertRaises(ValueError):
                exact_mcnemar_p(invalid, 0)


class HolmTests(unittest.TestCase):
    def test_original_order_step_down_running_maximum(self):
        self.assertEqual(holm_adjust([.2, .01, .04, .03]), [.2, .04, .09, .09])

    def test_ties_zeros_ones_and_complete_ten_comparison_family(self):
        self.assertEqual(holm_adjust([0, .01, .01, 1]), [0, .03, .03, 1])
        self.assertEqual(holm_adjust([1]*10), [1]*10)
        self.assertEqual(holm_adjust([.001] + [1]*9), [.01] + [1]*9)

    def test_invalid_family_not_silently_dropped(self):
        for values in ([], [None], [math.nan], [math.inf], [-.01], [1.01], [True]):
            with self.assertRaises(ValueError):
                holm_adjust(values)


if __name__ == "__main__":
    unittest.main()
