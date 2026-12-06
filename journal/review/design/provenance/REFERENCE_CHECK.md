# Reference verification

Checked 2 December 2026.

Hoeffding, W. (1963). Probability inequalities for sums of bounded random variables. Journal of the American Statistical Association, 58(301), 13–30. DOI: 10.1080/01621459.1963.10500830.

Primary source: the original article, available as a scan at https://userpages.cs.umbc.edu/lomonaco/f08/643/hwk643/Hoeffding.pdf and https://www.cs.rpi.edu/academics/courses/spring06/random/hoefding.pdf. The retrieved primary-paper text for Theorem 2, Eq. (2.6), states the independent bounded-summand inequality. The publisher DOI resolver did not open through the retrieval service; the retained DOI is supplied as the canonical reference link, not as a claim of successful publisher-page access.

Section 4 applies the theorem to source means with support [-1,1]. A union bound over the positive and negative tails gives 2 exp(-n epsilon^2/2), yielding the radius sqrt(2 ln(2/alpha)/n). This is the manuscript's own specialization of the theorem. Clipping to [-1,1] preserves coverage of a parameter known to lie in that range. The primary per-comparison alpha of 0.025 and the fixed-fit target come from the frozen D5 protocol, not from the statistical reference. The remaining design statements derive from the included project records.

The citation is foundational and directly relevant to the analysis. No unrelated journal citations were added to this experimental-design section.
