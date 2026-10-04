# v0.5 author-review PDF visual inspection

Status: PASS for author review, with the explicitly retained format and source-image limitations below. This is not journal-template acceptance or an additional scientific validation.

## Inspected final files

| Document | Pages | Source SHA-256 | PDF SHA-256 |
| --- | ---: | --- | --- |
| `paper/mise-manuscript-v0.5.md` → `paper/review-pdf/mise-manuscript-v0.5-author-review.pdf` | 42 | `bace24cfc36cffbbecebf1395ed13561f99a2343357a6e2ae0b1180c11b02b74` | `3696bf4ade653625e8b5db761c64aa1603207d7a59ef370e63a83d728f024943` |
| `paper/mise-supplement-v0.5.md` → `paper/review-pdf/mise-supplement-v0.5-author-review.pdf` | 49 | `3e46568b5e3767d0d5b1c7aada94ba8782226aa4044e36c956f64f94b4887c5c` | `48b75c3a32d1e5a43f8915c8f6534349928ddad4e1fefee39fd9cabfe51849ac` |

The formatter is `paper/scripts/build_v05_review_pdf.py`; both build-audit JSON files in this directory bind source hashes, PDF hashes, figure hashes, placement scales, table checks, and page inventories. The main PDF was byte-identical across the final repeated formatting passes. Formatting does not import simulator, policy, estimator, or robotics code.

## Actual visual inspection coverage

All 91 pages were rendered to PNG and visually reviewed in the 13 contact sheets in `pdf_rendered_pages/manuscript/` and `pdf_rendered_pages/supplement/`. The final supplemental sheet covering pages 41–48 was re-opened after the final Table S10 caption fix. Source hashes remained fixed throughout this review.

Additional full-page checks covered manuscript pages 1, 9–11, 23, 29–31, 36–37, and 39–42, and supplemental pages 16–17, 20, 22, 26, 28–29, 33, 39–41, 43–44, and 46–48. These targeted the title/abstract, equations and authority descriptions, long references, complete registered comparisons, architecture, A/B results, every actual-frame grid, complete checkpoint hashes, wide literature tables, multi-page numeric tables, all clean-study seed rows, signed class-recall changes, and supplemental plots. Several unchanged pages were also inspected in the preceding pagination pass.

Inspection is more than file-existence checking: source-frame images and final rendered frame plates were opened, the final architecture was independently checked at publication width, the PDF page images were inspected, and table-content extraction was checked mechanically.

## Results and corrections

- No missing, clipped, or visibly overprinted figure panel or caption was found in the final pages. All 12 main and three supplementary figures are embedded; the complete captions are on the same pages as their figures.
- A preliminary architecture reduction produced unreadably small type. The figure owner rebuilt the vector diagrams at native publication width; final Figure 1 and Figures 2–8 were rechecked. Their minimum embedded label size is 8.516 pt at 180.34 mm width.
- The nominal-frame panel titles were shortened to preserve separation, without changing source images or provenance. Main frame plates use minimum embedded type of 8.282 pt (Figures 9 and 11) or 8.400 pt (Figures 10 and 12). Supplementary Figure S3's full caption requires a 174.879 mm width; its minimum embedded type is 8.049 pt. All were visually readable in the full-page proof images. Captions are 9 pt and are not automatically reduced.
- Preliminary table pagination separated continued/lettered captions from tables and omitted repeated continuation headers. The renderer now preserves complete rows, associates the nearest Table-caption paragraph and intervening explanatory paragraphs, and repeats captions and column headers on subsequent pages. The S10 definition and sign convention accompany both of its pages.
- Table S5 initially cramped adjacent numeric columns despite spare width at the right. Balanced seven-column widths corrected this. Its complete 25-condition rows remain visible, including the three final combined conditions on the continuation page.
- Main body type is 10.6 pt. Table text is 9 pt, with 8.4 pt monospace used for full code strings/hashes. Wide tables use landscape pages. All ten 64-character checkpoint hashes were visually checked for fit and mechanically checked in extracted text.
- Exact source-order PDF extraction checks passed for all 55 main-table data rows / 313 cells and all 193 supplementary data rows / 1,362 cells. These include Table S9's 50 environments × seven outcome columns and Table S10's support row plus all 25 conditions × seven classes. Whole-row checks ensure that no row is divided between pages. Counts refer to rendered data rows, not statistical units.
- Mechanical final checks report zero off-page text spans and zero replacement glyphs. All 42 main and 49 supplementary page previews exist. There are no blank pages; sparse dedicated-table pages are intentional. Superseded preview pages/contact sheets were removed only inside these new v0.5 preview directories.

## Retained limitations and next-format choices

This is a single-column author-review layout with deliberately separate figure/table pages, not a journal submission template. Its whitespace and 91-page total should not be interpreted as a proposed final page budget. The reference paragraph at the main pages 29/30 boundary continues with its final proceedings link; it is complete, but a journal-template pass should keep individual reference entries together. Equations retain the source's readable inline notation rather than final mathematical typesetting.

Internal evidence and bibliography labels remain visible, but the renderer does not recreate cross-chunk internal PDF navigation; the Markdown sources retain the authoritative relative links. No missing bibliography text was detected. Author/declaration/access gaps remain visible rather than being filled with invented details.

Actual robot images retain their original 256 × 256 source resolution, historical camera clipping, and sampling limits. Figures 9–11 illustrate a clearly identified historical seed-1001 deterministic-controller episode, not the final learned-gate experiment; nominal condition does not mean recovery-free. Figure 12's sham and disturbed images are parallel branches, not sequential states. Figure S3 contains held-out source-8001 training-target examples, not runtime predictions. Labels and visible contact-like configurations do not independently certify physical predicates. No cropping, synthetic frame creation, new scene rendering, interpolation of missing physical states, or model execution was used.

See `FRAME_FIGURE_VISUAL_QA.md`, `FRAME_INVENTORY_AND_GAPS.md`, and each frame plate's provenance JSON for source-level checks and unavailable fields.
