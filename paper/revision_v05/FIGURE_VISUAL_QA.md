# Consolidated figure and table visual QA — v0.5

Status: **PASS at the reviewed full-width author-review size, with disclosed source-resolution limits.** This is a content and readability review, not merely an asset-existence check. Final PDF placement is independently recorded in [PDF_VISUAL_REVIEW.md](PDF_VISUAL_REVIEW.md).

All 15 figures were opened as rendered images and inspected: 12 main figures and three supplementary figures. The detailed records are [quantitative/architecture QA](QUANTITATIVE_FIGURE_VISUAL_QA.md) and [actual-frame QA](FRAME_FIGURE_VISUAL_QA.md). Five figures contain real frame grids; four are the requested main-paper sequences and one supplementary grid illustrates supervised labels. Diagrams are conceptual illustrations, not simulated or generated robot evidence.

| Figures | Status | Principal checks and remaining boundaries |
| --- | --- | --- |
| 1, architecture | PASS | Separate learned inference, legal authorization, DAG, deterministic execution, online verification, bounded fixed-score recovery and evaluation-only paths. The Experiment-B transform affects gate RGB only; an unchanged camera path feeds execution. No evaluation feedback enters learning. |
| 2, task DAG | PASS | Seven nodes, four prerequisite edges and a separate six-call schedule; concurrency is not mistaken for a graph dependency. |
| 3, gate semantics | PASS | Input, label and legal-set semantics, including accepted completed-phase predictions; no privileged graph/history input to the network. |
| 4, recovery/severity | PASS | Separate populations; zero-based percentage axes; stored marginal intervals; registry and joint-factor confounds stated. |
| 5, offline/closed-loop contrast | PASS | All five fits; zero-based accuracy axis with percentage ticks through 100% and label headroom; observed counts and first-veto categories; no correlation or pooled model inference. |
| 6, Experiment A | PASS | B3/B5 denominators distinguished; per-model rather than pooled counts; deterministic B5 explicitly unavailable; no withheld interval fabricated. |
| 7, Experiment B | PASS | All ten matched contrasts and saved nominal intervals; −100 pp endpoint visible; missing control and amendment status retained in caption/table. |
| 8, evidence synthesis | PASS | Equal-weight outcome paths and bounded scope; no claim of beneficial learned monitoring or universal impossibility. |
| 9, nominal-condition sequence | PASS with resolution limit | 16 actual, uncropped panels from one historical successful episode containing a correction; not a final A/B rollout. |
| 10, handoff micro-sequence | PASS with resolution limit | 12 actual panels, chronological phase labels; fine contact certification cannot be inferred from 256 × 256 pixels at 2 Hz. |
| 11, recovery sequence | PASS with resolution limit | 12 actual panels; the detection instant lies between saved frames and is not fabricated. |
| 12, invalid-state example | PASS | Three actual images; sham and disturbance are parallel branches, not a synthetic sequential movie. |
| S1, readiness/dwell | PASS | Diagnostic and intervention populations separate; counts, saved paired uncertainty and nonconfirmation explicit. |
| S2, offline condition panel | PASS | All 25 conditions × five fits, shared 0–100% scale and printed values; full supplementary-page placement required. |
| S3, labeled transitions | PASS | Ten actual held-out JPEGs in five pairs; exact sampled commands and active-phase targets. Saved metadata supplies times/action indices; physical predicates and completed-ID lists remain unavailable. |

## Publication-size corrections and intentional redundancy

The first oversized quantitative drafts failed reduction testing: labels would have been 4.4–6.6 pt at 180 mm. They were rebuilt and visually rechecked at native 180 mm with a minimum 8.5 pt text size. Figure 1 uses 180 × 90 mm (16:8), a readability-driven increase from 16:7. The requested font hierarchy was adapted to actual publication size rather than retained on an oversized canvas. Frame labels are approximately 8.4–8.5 pt at design width. The final PDF review measures actual embedded scaling; single-column reproduction is not approved for these plates.

Figures 5 and 7 intentionally reuse observations for different questions: offline/online mismatch versus the complete paired comparison family. Consolidation is optional at the journal-format stage, not a scientific correction. Figures 9–11 intentionally reuse frames from the same episode; this does not create additional experimental replication. No per-grid duplicate image panels were found. Original clipping of arm B is retained, not repaired with synthetic imagery.

The old signed class-recall visualization is replaced by the complete accuracy heatmap in S2. Table S10 retains all stored signed class-recall differences and support counts, so the visual change does not suppress negative changes or near-zero values. Across figures, labels, markers, hatching or printed values supplement color distinctions.

## Tables

There are **seven numbered main tables and ten numbered supplementary tables**. S3 has a continuation and S4 has A/B parts; those are not counted as additional numbered tables. Source-builder filenames retain historical internal numbers, while assembled supplement numbering follows appearance.

- Tables 1–3: authority boundaries, six-call task schedule and compact study index; full provenance is in supplementary study cards S1.
- Tables 4–5: exact recovery and gate results, including saved uncertainty where available; duplication with Figures 4–5 allows exact numerical inspection.
- Table 6: Experiment-A true-state denominators and applicability, not pooled fit counts.
- Table 7: all ten Experiment-B rows, raw versus Holm-adjusted tests and nominal intervals; landscape placement required.
- S1: readable study cards, not nested machine JSON dumped into narrow cells.
- S2: closest-work comparison; landscape layout and wrapping required.
- S3: full checkpoint hashes and exact runtime calls; no truncation of identifiers.
- S4: previously saved uncertainty, with inferential unit and pointwise status explicit.
- S5: all offline conditions and five fixed fits, without implying independent model-condition environments.
- S6: all applicable A comparator counts and missingness boundaries.
- S7–S8: complete B contrasts and heterogeneous stopping mechanisms.
- S9: all 50 × seven clean-study outcome cells, distinct from Experiment B.
- S10: all 25 × seven signed class-recall changes and per-model support counts; display arithmetic only.

Wide supplementary tables require landscape pages and repeating or locally intelligible headers. The final PDF review is authoritative for page-break, clipping and continuation checks. Historical result artifacts and earlier manuscript versions are unchanged.
