# MISE publication review findings — v0.3

Date: 2026-09-30. Frozen base: `c0c3a549ca057b2cd59c7c45c06d099b201e2bc6` (“Draft experimental setup and results with traced publication assets”). This is an assistant-conducted scientific and visual review, not author approval or journal peer review. No separate author annotations were supplied. No experiments, result changes, figure regeneration, or edits to existing files were performed.

Reviewed: [v0.2 manuscript](mise-manuscript-v0.2.md), [publication index](publication-index-v0.2.md), [draw.io specifications](drawio-specifications-v0.2.md), [publication audit](publication-audit-v0.2.json), all seven figures and six tables, and the [evidence matrix](../docs/research/paper-evidence-matrix.md), [claim ledger](../docs/research/paper-claim-ledger.md), and [statistical audit](../docs/research/paper-statistical-audit.md). The resulting [v0.3 manuscript](mise-manuscript-v0.3.md) preserves the frozen title, hypothesis, four contributions, terminology/claim contract, Sections 1–4, and external references.

## Must fix

1. **Open before final typesetting: figure-label readability.** All seven full plates contain ordinary labels below 6 pt when proportionally fitted to a provisional 180 mm width. None should be accepted as publication-ready merely because its source SVG uses nominal 9 pt text. Reflow, split panels, and enlarge essential labels at the intended final dimensions; moving a plate to supplementary material alone does not solve readability. Preserve underlying values, frames, failure cases, and provenance.
2. **Open before final typesetting: table fitting.** Tables 1, 3, 4, and 6 are not suitable for unreviewed single-column placement. Dense blocks require a designed two-column-width layout, wrapping, separation, or supplementary placement; do not solve width by shrinking text. The Markdown source has no final typeset dimensions, so no actual printed width is asserted.
3. **Resolved in v0.3 text: intervention targets.** Results 5.5, Table 4, Discussion 6.3, and the Figure C caption now distinguish original-label agreement after an image swap from accuracy against the replacement phase. Table 4 separately identifies matching-command targets as recorded controller phases and incompatible-command targets as WAIT. The unchanged v0.2 standalone table must not silently replace these corrected v0.3 notes during export.
4. **Resolved in v0.3 text: phase-lag interpretation.** All 30 strong-contrast decision streams are `1, 1, 2, 2` at eligible phases `1, 2, 3, 4`. The rejected estimate is behind completed phase 3; it does not decrease temporally, and it does not demonstrate backward physical motion. Discussion 6.4 states this explicitly.

## Publication-size figure review

No journal dimensions are frozen. The audit uses provisional widths of 90 mm and 180 mm, a 240 mm height cap, a severe-label flag below 6 pt, and an advisory 8–9 pt body-label target—not publisher rules. Measurements include inherited SVG font sizes and transforms. All paired-width proofs were visually inspected; they downsample existing PNGs, so SVG metrics, not on-screen apparent size, determine physical text size. Raster proofing may soften thin lines. No figure reaches the height cap. At 90 mm, all reported 180 mm text sizes halve.

The [measurement record](figure-readability-v0.3.json) and [read-only-source audit script](scripts/audit_figure_readability_v03.py) retain source hashes, individual text runs, scales, and selected numerical range checks. Figures below refer to unchanged v0.2 masters; placement proposals are not executed moves.

| Figure | Minimum / median text at 180 mm | Readability, duplication, scale, and emphasis finding | Recommended disposition |
| --- | --- | --- | --- |
| A — Recovery | 5.31 / 5.31 pt | Angled labels and failure annotations are small. Paired recovery and candidate panels overlap Table 2; severity/failure panels overlap Table 3. The candidate point/CI axis is zoomed around the high-success range rather than zero-based; its limits must remain explicit. Four historical panels can dominate the learned-gate narrative. | Compact paired recovery and severity context in main; detailed registry/failure panels in supplement. |
| B — Handoff | 3.59 / 5.13 pt | Minimum is a log-axis superscript; ordinary labels still reach only 5.13 pt. Six panels combine selected mechanisms, readiness, and intervention efficacy. Confusion counts and derived rates are related, not independent evidence. Zoomed rate axes and the logarithmic threshold axis need readable labels. “Not scored” concerns readiness, not exclusion from the full-task denominator. | Full diagnostic plate in supplement, split for readability. Keep failed dwell confirmation explicit in main Results/Discussion. |
| C — VLA generalization | 4.65 / 4.65 pt | Dense model×trajectory labels and modality panels are too small. Three metric facets repeat Table 4. The 96.8–98.0% heatmap is a deliberate narrow scale, not a full-range success map; model offsets are display jitter. Caption now explains original-label agreement and jitter. | Compact trajectory/classifier evidence in main; full matrix and detailed modality diagnostics in supplement. |
| D — Offline OOD | 4.42 / 4.42 pt | About 224 mm tall at 180 mm wide. Native corruption axes are not interchangeable severity units. Signed colorbars are asymmetric (class −5/+90 pp; trajectory −1/+40 pp), so equal saturation does not mean equal magnitude. Combined-condition residuals are exploratory, not causal interactions. | Full plate in supplement with readable splits; optional compact contrast bridge in main. Caption now warns about color scales. |
| E — Clean closed loop | 3.30 / 4.57 pt | Fifty seed labels are smallest; success intervals duplicate Table 5. The large secondary latency panel competes with matched outcomes and authorization routes. Preserve the first-call outlier and explicit logarithmic latency axis if moved. Five models do not create 250 independent environments. | Compact paired outcome/authorization summary in main; complete seed matrix and latency detail in supplement as needed. |
| F — Contrast boundary | 4.33 / 4.87 pt | Native images occupy much of the plate; rule labels and footers need more space. Physical success and gate rejection are distinct endpoints, not redundant panels. Preserve the mismatch `2` versus legal `{3,4}`, and distinguish 30 stops from 29 additional failures. Rate axes retain 0–100%. | Central main-paper figure after reflow; move long provenance/test footers to caption/table. |
| G — Task montage | 3.95 / 3.95 pt | Eight frames contain seven unique images; initial/phase-1 repetition marks authorization without motion. Small phase/time labels and grasp regions limit inspection. Fixed-view arm clipping is inherited; frames cannot certify contact. A large qualitative montage would displace quantitative evidence. | Full stream in supplement; optional small main-paper selection must identify omissions and retain unaltered frames. |

Selected C/D checks found no values clipped by their plotted numerical ranges. This does not certify every visual encoding: the narrow/asymmetric scales still require the explicit interpretation above. Compact selections must retain access to all unsuccessful or weak conditions, not become favorable-result filtering.

## Six-table review

Width findings are layout risks, not measurements of an unavailable journal-rendered PDF. No standalone table file was changed; numerical rows remain in v0.3 pending reflow.

| Table | Width / duplication | Denominators and statistical interpretation | Disposition / action |
| --- | --- | --- | --- |
| 1 — Component roles | Six prose-heavy columns; repeats the shorter Method 3.1 component table and architecture specification. | Roles are definitions, not measured performance. Keep learned authorization separate from deterministic execution and privileged scoring. | Expanded version in supplement; retain concise method table in main. |
| 2 — Recovery | Separate rate/paired blocks are plausible at double-column width; overlaps Figure A but supplies exact paired tests. | 100 matched environments per condition, not independent arms. Whole-registry restrictions also remove default fork correction; they are not pure ranking ablations. Historical tests are exploratory. | Main, compact blocks. v0.3 uses readable condition names and adds registry-confound clarification. |
| 3 — Robustness/handoff | Eleven-column blocks are too dense; selected taxonomy summaries overlap A/B. | 100 reused seeds per severity; fork diagnostics cover 36 selected seed–severity cases, 28 seeds, and 72 handler events; handoff diagnostics cover 50 selected cases from 28 seeds. Wilson marginal CIs are not paired-effect CIs. | Full table in supplement, retaining all exclusive failure categories. v0.3 labels Wilson intervals explicitly. |
| 4 — Offline VLA | Long population fields and multiple metric/intervention blocks; repeats C. Fixed individual/identical aggregate rows need not all appear in main. | Five fits share four fixed test trajectories; fresh data represent 24/25 attempts. Record/image/trajectory counts differ. Model SD is not a population CI. Intervention targets are now explicit. | Short performance block in main; full model/intervention records in supplement. Must retain failed collection and dependence notes. |
| 5 — Closed loop | Multiple outcome, route, and paired-test blocks; duplicates E/F. Ten identical clean paired rows can be summarized with a pointer to all ten tests. | Clean: 50 matched environments and five gates; contrast: 30 environments and one checkpoint. Separate Holm families; zero discordance is not equivalence. Strong-condition zero physical/controller failures reflects early stopping. | Compact main table; full pair/route records in supplement. v0.3 adds an immediate truncation footnote to that zero. Do not pool comparisons. |
| 6 — Legacy Intel runtime | Nine columns with repeated hardware/protocol context; disproportionate to secondary deployment evidence. | 30 warmups and 300 timed prepared-input calls per device on one machine; different model/timing scope from CUDA. No corrected accuracy, independent deployment CI, or throughput claim. | Supplement. Optional precision reduction and caption-level common metadata during formatting only. |

## Results cross-check

Every subsection was checked against all three governing research documents and its traced records. No numerical contradiction or basis to change the frozen title/contributions was found.

| Results | Evidence / ledger support | Interpretation retained |
| --- | --- | --- |
| 5.1 Recovery | Matrix A–B; S4 and qualified recovery claims | Matched 15/15/96 successes per 100; whole-registry confound; exploratory inference. |
| 5.2 Robustness | C–E; qualified robustness claims | Severity 91/62/31/12 per 100; privileged diagnostic is not a policy; selected mechanisms are not population rates. |
| 5.3 Readiness/dwell | F–H; S5/S10 | Conditional readiness denominator; frozen confirmation; primary dwell efficacy criterion not met. |
| 5.4 Fixed VLA | I–J/P; S1/S2/S6 | Five fits on the same four represented test trajectories; ACT failures are not an adequate comparator. |
| 5.5 Fresh VLA | K; S7 | Success-conditioned 24/25 sources; model SD distinct from trajectory variation; image-swap target clarified. |
| 5.6 Offline OOD | L; qualified robustness claims | Same 24 trajectories and five models; checkpoint 2026 is only one fit; no individual clean-transition attribution. |
| 5.7 Clean closed loop | M; S1/S5/S8 | All seven variants 47/50; compatibility without gate benefit or equivalence; completed-progress authorization retained. |
| 5.8 Contrast | N/L; S9 | One checkpoint, 30 matched environments; 30 rejections but 29 added failures; gate-only perturbation. |
| 5.9 Runtime | J/M–O; qualified deployment claims | Descriptive component timings, first calls retained; historical Intel and corrected CUDA scopes not interchangeable. |

The later historical archive supersedes earlier local-only availability warnings, not their scientific limitations. v0.3 changes “Moderate-to-clean” to “Clean-to-moderate” to match the frozen comparison direction; its zero-discordance result is unchanged.

## Should fix

- Before final layout, implement the main/supplement allocation above to reduce repeated metrics and oversized secondary panels. Maintain links to complete records and keep failed ACT/dwell outcomes in main prose.
- Select journal dimensions, then proof every rebuilt figure/table at its actual insertion size. Retain source/hash mappings for any new exports; do not overwrite v0.2 masters.
- Treat the existing draw.io specifications as specifications, not delivered editable figures. Complete and verify any required architecture/control-flow artwork in the journal-format pass; no diagram was created here.
- Export corrected v0.3 table notes and captions with any later condensed tables/figures. The unchanged publication index and standalone v0.2 exports are historical assets, not an automatic final-layout package.

## Optional

- Reduce excessive displayed runtime or p-value precision while retaining full precision in provenance records.
- Include a small unchanged task-frame selection in main only if it clarifies the task better than the method description; keep the full sequence accessible.

## Deliverable and readiness

Added Discussion (§6.1–6.5), Limitations (§7.1–7.6), and Conclusion (§8). All five requested discussion questions and all nine mandatory limitations are explicit. No Abstract was drafted and no new external citation was introduced. No reported numerical result or headline contribution was removed. Diagnostic “accuracy” was narrowed to its actual retained-label target; phase-regression wording was bounded to lag relative to executor progress. Gate utility is described as inspectable component analysis, not demonstrated success improvement, hazard detection, or safety assurance.

**Ready to begin a bounded final-Abstract and journal-format pass after author review; not submission-ready.** The unresolved must-fix layout items remain. Final journal dimensions, compact exports, and any required editable diagrams need verification before publication. [Manuscript audit](manuscript-audit-v0.3.json) records preservation, source hashes, numerical/structural checks, the 30 strong-condition sequences, and the limits of automated checking. This phase stops without starting that next pass.
