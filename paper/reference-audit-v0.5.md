# Reference audit — v0.5

Verified 2026-10-04 (author-facing date, Asia/Seoul) from research HEAD `16166b661d4d593e43d005cb24e2e7f35fc6487f`. The bibliography contains **29 entries**: R01–R24 preserve the audited robotics/deployment identities; R25–R29 add directly verified statistical-method records needed by the completed A3 and Experiment-B analysis. No reference was invented or cited only from memory. This is a focused manuscript audit, not an exhaustive priority search.

## Identity verification

Every R01–R24 entry was revisited through its primary proceeding, original PDF/arXiv record, official conference record, vendor documentation, or publisher-deposited Crossref metadata. The existing detailed method/evaluation comparisons in `docs/research/literature-review-matrix.md` and `docs/research/closest-work-comparison.md` remain the basis for technical comparisons; bibliographic pages are not substituted for those full-text inspections. No existing title, displayed author order, year, or venue required correction. Bibliography and structured details: [references-v0.5.md](references-v0.5.md), [reference-audit-v0.5.json](reference-audit-v0.5.json).

| Entries | Primary identity check / outcome |
| --- | --- |
| R01 / R07 | Published PDF first pages retrieved read-only and inspected. Anthony Brohan-first RT-2 and Michael Ahn-first SayCan bylines remain; conflicting PMLR export order is not silently imported. PDFs retain historical SHA-256 values `8f3d59bff529775c667091c8b1b8be090b6bec8bd8f90cbf54a15721f50ee3f1` and `9e1def538639b144c84d10dc5b3fe411c48b0955a4d9284ad4d231fc6f45a8ab`. |
| R02–R06, R08, R10–R13, R17–R18 | Official proceedings and, for R06, original ICLR PDF identity checked; conference/proceedings-year distinction retained. |
| R09 / R14 / R16 / R24 | Publisher-deposited Crossref metadata checked for exact title, author order, venue, pages, DOI, publication year; relevant author preprints retained for methods. |
| R15 / R21 | Versioned primary arXiv records revisited; remain explicitly versioned preprints. No unverified venue change. |
| R19 / R23 | Official CVF citation metadata checked directly after browser access limits. |
| R20 | Official ICML 2026 program retrieved directly; title/conference identity consistent. Method claims remain tied to inspected arXiv v2; no unverified pagination or DOI. |
| R22 | Official versioned OpenVINO documentation revisited. Access date updated; 2024 is document version, not measured runtime version. |

The browser could not ingest the two large PMLR PDFs and some publisher pages. Direct read-only HTTPS retrieval succeeded for those records; this is an access-path limitation, not a source substitution. All full author lists previously retained in the machine-readable record remain available. First-page extraction is only bibliographic verification, not a fresh full-text review.

## Added statistical records

| ID | Verified citation | Exact use and boundary |
| --- | --- | --- |
| R25 | Toshiro Tango (1998), *Equivalence test and confidence interval for the difference in proportions for the paired-sample design*, Statistics in Medicine 17(8):891–908. [Primary record](https://www.eiti.uottawa.ca/~nat/Courses/csi5388/Tango.paired.pdf). | Cited for nominal paired-score interval, especially equations 24–26,33–34. Despite title, MISE performs no equivalence test. Not an exact interval. |
| R26 | C. A. Field and A. H. Welsh (2007), *Bootstrapping clustered data*, Journal of the Royal Statistical Society: Series B (Statistical Methodology) 69(3):369–390. [Primary record](https://rss.onlinelibrary.wiley.com/doi/abs/10.1111/j.1467-9868.2007.00593.x). | Supports dependence-preserving cluster-resampling motivation, not exact coverage or generalization for MISE selected 24-trajectory finite panel. |
| R27 | Quinn McNemar (1947), *Note on the Sampling Error of the Difference Between Correlated Proportions or Percentages*, Psychometrika 12(2):153–157. [Primary record](https://doi.org/10.1007/BF02295996). | Historical paired-proportion test identity. MISE exact two-sided conditional-binomial implementation is specified explicitly in Methods and frozen code, not misattributed as a quote of the original asymptotic formula. |
| R28 | Sture Holm (1979), *A Simple Sequentially Rejective Multiple Test Procedure*, Scandinavian Journal of Statistics 6(2):65–70. [Primary record](https://www.jstor.org/stable/4615733). | Step-down multiplicity correction applied to the full study-specific p-value family; not simultaneous confidence intervals. No DOI asserted after Crossref lookup unavailable. |
| R29 | Edwin B. Wilson (1927), *Probable Inference, the Law of Succession, and Statistical Inference*, Journal of the American Statistical Association 22(158):209–212. [Primary record](https://www.tandfonline.com/doi/abs/10.1080/01621459.1927.10502953). | Marginal score intervals for single proportions; not paired-effect intervals. Original 1927 publication date retained, not online digitization date 2012. |

R25, R26, R27, and R29 also have inspected publisher-deposited metadata at their exact DOI. R28 is checked against the original published paper and the [journal issue contents](https://www.jstor.org/stable/i412579); no DOI is asserted because the attempted Crossref lookup did not yield a record. Digitization dates are not substituted for historical publication dates.

## Citation-use verification

The assembled main manuscript contains 38 author–year citation occurrences before its bibliography, covering all 29 references. All 29 bibliography anchors are unique; there are no undefined citation anchors or uncited bibliography entries. Supplement S2 names nine literature records using stable printable R identifiers and points to the shared verified bibliography. The standalone comparison also supplies primary-text section anchors. These are source-level checks; final PDF navigation/layout is checked separately by the publication audit.

Nearby claim use was checked against the retained primary-anchored literature review. Robotics citations support the described roles, task/evaluation scope, or explicit comparison, not performance transfer to MISE. R23 supports ResNet identification; R24 supports MuJoCo identification without a fidelity guarantee; R22 supports tool identification without establishing the installed runtime. R25–R29 identify distinct statistical methods, with their approximation, multiplicity and dependence limits stated in §4.5. The manuscript makes no priority or unmatched performance-ranking claim. No citation-specific must-fix issue remains in the checked assembly. Source reassembly should rerun anchor/count checks rather than assume these counts cover a later revision.

## Remaining publication qualifications

- Recheck R15/R21 venue status and R20 final pagination at eventual submission; the currently cited versioned identities are verified and sufficient for this draft.
- Preserve the R01/R07 author-order exception in any later BibTeX export.
- Keep Tango intervals nominal, score-based, and distinct from exact McNemar p-values and Holm adjustment. The original statistical articles do not make the success-conditioned simulator sample broadly representative.
- The 24-entry starting bibliography is not an exhaustive closest-work census. Novelty positioning remains a bounded comparative argument, not a “first” claim.
