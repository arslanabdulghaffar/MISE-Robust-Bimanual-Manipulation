# MISE author-review inventory — v0.4

Prepared 2026-09-30 from verified private research HEAD `bbb4d8803c431d1048e3f014aab701ea78c98f79` (“Review publication layout and draft discussion limitations and conclusion”). The [complete manuscript](mise-manuscript-v0.4.md) is an author-review draft, not a publisher-formatted or submission-ready paper. Earlier manuscripts, experimental artifacts, checkpoints, protocols, and saved trajectories remain unchanged. No simulation, training, inference, OOD evaluation, or closed-loop study is run in this phase. No PDF is generated.

## Manuscript content and frozen claims

Present: frozen title; Abstract; seven keywords; Introduction; Related Work; Method / Proposed Framework; Experimental Setup; nine Results subsections; Discussion; Limitations; Conclusion; declaration placeholders; References; figure/table placement records and captions; internal evidence notes and the preserved editorial claim contract.

The title, central hypothesis, and four contribution statements remain verbatim. The contribution is an explicitly bounded integration and systems analysis: learned progress authorization, validated DAG, deterministic camera-guided execution, online checks, finite recovery, and independent physical scoring retain separate roles. Clean matching is not a gate-induced task-success gain, equivalence, or noninferiority. Gate rejection is not demonstrated hazard detection or safe stopping. The contrast experiment uses one checkpoint, not five-model closed-loop OOD validation.

**Keywords:** Vision–language robotics; Bimanual manipulation; Task-progress estimation; Constrained execution; Robot failure recovery; Hybrid robotic systems; Simulation-based evaluation.

The 239-word Abstract was drafted after the nine Results subsections were rechecked against the [evidence matrix](../docs/research/paper-evidence-matrix.md), [claim ledger](../docs/research/paper-claim-ledger.md), [statistical audit](../docs/research/paper-statistical-audit.md), and their frozen study notes. It selects three numerical anchors; historical recovery and negative dwell findings are described without adding another set of headline numbers.

| Abstract claim | Exact frozen evidence and unit | Boundary retained |
| --- | --- | --- |
| Mean record accuracy 97.333% | [Fresh aggregate](../artifacts/research/vla_fresh_holdout_five_seed.json), `model_seed_variation`; five fits on 24 represented source trajectories from 25 attempts | Success-conditioned within-task classifier data, not robot success; model variation is not independent trajectory sampling. |
| Each clean variant succeeds on the same 47/50 environments | [Clean analysis](../artifacts/research/vla_closed_loop_50_analysis.json), `variants`, `paired_comparisons`, matched seed records; ungated, structural, five learned models | No observed gate rejection or clean success advantage; no equivalence claim. |
| Strong contrast reduces clean 29/30 to 0/30 | [Contrast analysis](../artifacts/research/vla_closed_loop_contrast_analysis.json), `variants`, paired comparisons and rejection records; one checkpoint, 30 matched environments | Gate-only perturbation; 30 stops but 29 additional failures; no inferred successful unexecuted suffix. |

The Abstract does not headline the four-trajectory fixed-test perfect score, contaminated prototype accuracy, readiness specificity, dwell development effect, ACT superiority, or legacy device latency.

## Figure disposition

Stable A–G identifiers support cross-version author review. Supplement suffixes identify readable splits of the same frozen evidence, not new studies. Final publisher numbering is deferred. SVG is the vector-layout source; PNG is a review preview. No PDF export is claimed verified in this phase. Layout decisions use provisional 90/180-mm insertion widths with a 240-mm artwork-height cap; these are not a chosen journal's requirements.

The [figure manifest](figures/v0.4/figure-manifest.json) supplies per-plate captions, sizes, dispositions, inputs/field selectors, and output hashes; the [layout audit](figure-layout-audit-v0.4.json) records measurements and proofing limits.

| Family | Main paper | Supplementary material | Purpose and placement |
| --- | --- | --- | --- |
| A — Recovery | `figure-a-recovery` | `figure-a-s1-recovery-detail` | Recovery context and severity boundary, §§5.1–5.2. Detailed registry/failure accounting is supporting evidence. Table 2 carries compact exact inferential evidence. |
| B — Handoff | None | `figure-b1-handoff-readiness`; `figure-b2-dwell-confirmation` | Separate selected mechanisms/conditional readiness from intervention efficacy, §5.3. The failed primary dwell confirmation remains explicit in main Results and Discussion. |
| C — VLA generalization | `figure-c-vla-generalization` | `figure-c-s1-modality-detail` | Model/trajectory structure, §§5.4–5.5. Table 4 supplies compact exact classifier metrics and denominators. Image-swap values are original-label agreement. |
| D — Offline OOD | None | `figure-d1-visual-severity`; `figure-d2-language-combined`; `figure-d3-class-loss`; `figure-d4-trajectory-loss` | Full bounded shift coverage and signed losses, §5.6. Main text retains the strongest weakness and model/trajectory qualifications; no favorable-condition filtering. |
| E — Clean integration | `figure-e-clean-closed-loop` | `figure-e-s1-seed-outcomes`; `figure-e-s2-gate-latency` | Shared outcome and authorization structure, §5.7. Full seed matrix and secondary all-call timing are readable supplements; no first-call trimming. |
| F — Contrast boundary | `figure-f-contrast-boundary` | No separate new plate; complete saved streams remain linked | Exact seed-9101 inputs and authorization mismatch, §5.8. Table 5 carries paired outcome inference; caption distinguishes one visual example from the 30-environment study. |
| G — Complete task | `figure-g-task-montage` | Original full-resolution saved frames and manifests remain accessible | Complete eight-boundary walkthrough, §3.2 or §5.7. Main placement implements this phase's explicit video-replacement priority and supersedes v0.3's supplementary recommendation. |

### Real-frame figures and image integrity

- **G:** only [Phase-4 seed 9001/model 2026](../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json). Eight fixed boundary/terminal frames, seven unique physical images. Initial and phase-1 states share time, pixels, and state; the first transition is authorization only. Annotations distinguish the upcoming phase from completed motion. The high-resolution stream was originally rendered from saved state; the policy consumed separate native images. No new simulator rendering or synthetic intermediate state is introduced.
- **F:** only the clean/moderate/strong `frames[3]` gate-input PNGs in the [seed-9101 stream](../artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/). Prediction 3 is accepted under clean/moderate input; strong predicts 2 when eligible phase is 4 and latest completed is 3. The error is a lagging estimate, not a temporal prediction decrease. No contrast normalization, image enhancement, or future strong-condition frame is introduced.
- Frames illustrate states, not physical-contact certification. The independent evaluator determines the episode endpoint. Fixed-view arm clipping and small visual features are limitations of the saved view, not permissions to synthesize missing evidence.

A–E are programmatic plots or diagrams of frozen numerical records. F/G are programmatic layouts containing unmodified saved raster observations and external vector annotations. Existing v0.2 SVG/PDF/PNG masters remain archival, not the default final-size insertion assets.

### Manual draw.io figures still required

| Figure | Status and source | Required author action / check |
| --- | --- | --- |
| 1 — Architecture | Main-paper placeholder; [frozen detailed specification](drawio-specifications-v0.2.md#figure-1--full-mise-system-architecture) and its provenance, not completed editable artwork | Recreate the authority/information-flow diagram. No evaluator-to-controller feedback arrow; no learned motor or learned planner label. Inspect final-size labels and retain editable source. |
| 2 — DAG and schedule | Main-paper placeholder; [frozen detailed specification](drawio-specifications-v0.2.md#figure-2--validated-task-dag-and-execution-structure) | Recreate only prerequisites 1→3, 3→4, 4→5, 1→6; distinguish independent nodes 2/7 from specialized schedule `(1∥7),2,3,4,5,6`. Six gate calls; completed-progress rule excludes 7. |

These are deliberate author-review placeholders, not missing research evidence. No fabricated editable diagram is represented as manually reviewed. Captions are finalized in the manuscript; actual diagram layout still requires completion and proofing.

## Table disposition

The six original evidence-table families are retained, but only concise Tables 2, 4, and 5 belong in the main paper. Supplementary Tables S1–S6 map to original Tables 1–6; expanded S2/S4/S5 preserve details removed from their compact main forms. Identical main/supplement headlines are cross-references to the same data, not additional observations. Final publisher numbering is deferred.

| Original family | Main or supplement | Distinct question / retained qualification |
| --- | --- | --- |
| 1 — Roles | **SUPPLEMENT: S1** | Detailed input/authority boundaries; concise component table already remains in Method 3.1. |
| 2 — Recovery | **MAIN: Table 2; expanded S2** | Matched benefit and registry sensitivity on 100 shared seeds; Wilson marginal intervals, exploratory exact tests, and removal of the fork candidate under restrictions. |
| 3 — Severity/failures | **SUPPLEMENT: S3** | Complete exclusive failure accounting under four repeated severities and visibility diagnostic; selected fork/handoff denominators remain separate. |
| 4 — Offline VLA | **MAIN: Table 4; expanded S4** | Fixed versus fresh classifier populations and model means; only four represented original test trajectories; fresh 24/25, dependent records, success conditioning, model SD not CI. Full modality diagnostics in S4. |
| 5 — Closed loop | **MAIN: Table 5; expanded S5** | Separate 50-environment/five-gate clean and 30-environment/one-checkpoint contrast blocks; distinct Holm families, paired effects, no equivalence, strong early-stop truncation. |
| 6 — Intel | **SUPPLEMENT: S6** | Historical prepared-input component timing on one machine; different legacy model, no corrected accuracy or robot-throughput claim. |

[Table inventory](tables/v0.4/table-inventory.json) identifies the exact Markdown/JSON/provenance files and layout controls. Captions state populations, units, uncertainty type, and limits. The full numerical content is not repeated as both a main chart and main table; figures emphasize structure or mechanism, while tables supply inferential values and denominator accounting. Any eventual line wrapping must preserve those notes.

## Reference and caption audit

The [reference audit](reference-audit-v0.4.md) records primary sources, author order, publication year/venue, preprint status, duplicates, and citation coverage for all 24 external references. Its verified bibliography is embedded in v0.4. Method claims remain tied to the retained literature versions; metadata updates are not new comparative evidence.

All 24 external references are supported by primary records, with 34 body citation links and no uncited, missing, or duplicate entries in the source manuscript. No author–year label or scientific claim needed revision. Verified enrichment adds DoReMi's pages/DOI, behavior-tree and LIBERO pagination, and the refreshed documentation access date. Final v0.4 anchor coverage is rechecked by the manuscript verifier.

Retain three qualifications during author review: RT-2/SayCan use the verified published-PDF author order rather than conflicting PMLR export order; RoboTwin 2.0's ICML 2026 identity is verified but its final volume/pages remain unverified and omitted; B2FF and SmolVLA remain versioned preprint citations, with venue status to be rechecked before submission. These do not invalidate the present citations. No DOI is invented and no uncited reference is added.

Captions are read with their asset, not merely scanned for keywords. Each specifies the relevant population and distinguishes classifier records, source trajectories, fitted models, matched environments, selected traces, or timing calls. Architecture captions describe structure, not sample-based performance. Real-frame captions distinguish one preregistered episode from aggregate success, gate input from visualization resolution, and symbolic completion from physical certification. Dwell confirmation remains negative; image-swap targets and truncated strong-condition endpoints remain explicit.

## Author-supplied information still unresolved

Nine explicit input categories remain: author names/affiliations; corresponding author; funding; acknowledgments; conflict of interest; data availability; code availability; applicable ethics statement; author contributions. No author identity, funding source, conflict absence, release promise, DOI, license, ethics approval/exemption, or contribution allocation is invented. Private Git archival is not public data/code availability. Select the target journal and approve declarations before submission formatting.

## Layout verification and remaining risks

All 15 new plates were visually inspected as PNG previews and checked against their captions by two assistants. The SVG audit measures text after transforms at each declared insertion width and checks canvas bounds. Every plate retains ordinary text of at least 8 pt; all artwork heights are at most 170 mm. No observed label collision or canvas clipping remains in these source layouts. These are source/preview findings, not a claim that a calibrated printed page or exported PDF has been inspected.

| Plate | Required insertion size, width × height (mm) |
| --- | --- |
| Main A | 180 × 85 |
| A-S1 | 180 × 135 |
| B1; B2 | 180 × 105; 180 × 145 |
| Main C; C-S1 | 180 × 125; 180 × 155 |
| D1; D2 | 180 × 170; 180 × 110 |
| D3; D4 | 180 × 170; 180 × 155 |
| Main E | 90 × 130 |
| E-S1; E-S2 | 180 × 150; 90 × 110 |
| Main F | 180 × 117 |
| Main G | 180 × 165 |

Do not insert a 180-mm plate at single-column width: its minimum text would fall to approximately 4 pt. The two 90-mm plates are independently laid out for single-column use. B and D are split supplements; the complete G grid remains main-paper material under the current instruction. Narrow classifier scales and asymmetric signed loss scales are explicitly labeled, and the full first-call latency outlier remains visible. G retains the fixed view's arm clipping; its complete sequence cannot reveal unsaved contact details. No crop or enhancement was used to disguise this source limitation.

The three main tables use at most five columns (Tables 2/4/5: five/four/five). Supplementary Tables S1–S6 have maximum block widths of two/four/five/four/six/four columns, respectively; the six-column S5 retains complete paired evidence and requires particular attention during typesetting. Long supplementary role and deployment tables are split into narrow blocks. A provisional minimum 9-pt table-body target is recorded, but actual typeset width, page breaks, and wrapping are not yet measured. Do not shrink table text to force a fit. Wilson intervals, model SD, matched-test direction, repeated-environment denominators, and development/confirmation status remain in captions or adjacent notes.

Caption review clarified the structural meaning of the artifact label “oracle,” the phase-versus-WAIT targets in command diagnostics, and the drawer/mug parallel branch in G. These are presentation corrections, not new scientific results. No change to the frozen title, hypothesis, contributions, or Results numerical values was required.

No PDF has been generated, so font embedding, PDF conversion fidelity, pagination, caption attachment, and printed final-size readability remain next-phase checks. The source/preview audit must not be described as a completed PDF review. Manual Figures 1–2 remain unfinished; internal M/N evidence anchors and stable A–G/table identifiers require a venue-specific mapping before submission, without breaking provenance. The manuscript's detailed Methods and Results may need length editing after author feedback, not deletion of unfavorable evidence.

Scientific risks are unchanged: one simulated task; narrow fiducial/scene/object/language distribution; success-conditioned data; deterministic motor execution; no demonstrated clean benefit from the learned gate; one-checkpoint targeted contrast; unresolved physical handoff mechanism; failed dwell efficacy confirmation; inadequate full-task ACT comparator; incomplete historical evaluated-weight binding; and legacy-only Intel timing. Layout improvements and a complete Abstract do not resolve these evidence limits.

## Exact proposed next phase: detailed author-review PDF — not executed

1. **Freeze inputs and author decisions.** Confirm the v0.4 commit, revalidate package/source hashes, request the nine metadata categories and a journal shortlist. Keep research files read-only. Do not delay an explicitly labeled author-review PDF solely to invent missing declarations; preserve placeholders if the author chooses to review before supplying them.
2. **Complete diagram sources.** Recreate/approve Figures 1–2 from the committed specifications. Independently check four DAG edges, registered parallel group, six boundaries, gate rule, deterministic motor path, and isolated physical scoring. Do not add observed-performance arrows or new mechanism claims.
3. **Build a separate explanatory source, not an expanded journal manuscript.** Use A4 portrait with a provisional 180-mm content width, ordinary labels at least 8 pt and body/captions comfortably larger; do not shrink plates to fit. Use SVG/vector plots and original saved raster frames. No new robot images, simulations, model outputs, or altered contrast inputs.
4. **Assemble the following ordered review modules.** Each module must link its source evidence and separate facts, interpretation, and limitations.

| Order | Review-PDF module | Existing source / visual |
| --- | --- | --- |
| 1 | Research problem and claim boundaries | Abstract, Introduction, frozen contribution/claim contract |
| 2 | MISE architecture | Manual Figure 1 and Method 3.1 |
| 3 | Component-by-component explanation | Method 3.3–3.7, Supplementary Table S1 |
| 4 | Task DAG versus execution schedule | Manual Figure 2; do not turn schedule arrows into prerequisites |
| 5 | Complete video-replacement walkthrough | Main G, followed by four enlarged two-frame spreads from the same eight saved frames; repeat the authorization-only initial transition note |
| 6 | VLA architecture, supervision, and acceptance rule | Method 3.3–3.4; diagram derived only from frozen implementation facts |
| 7 | Verification and bounded recovery mechanism | Method 3.5–3.7, Table 2, A/A-S1 |
| 8 | Main-result overview | Clean compatibility and contrast counterexample; no pooled study denominator |
| 9 | Physical robustness and visibility diagnostic | A/A-S1 and S3; exact failure categories |
| 10 | Handoff diagnostics and failed confirmation | B1/B2, Results 5.3; distinguish 93 reached from 100 attempted |
| 11 | Corrected VLA reproducibility | Table 4/S4; original four-trajectory test and contamination correction |
| 12 | Fresh holdout and modality sensitivity | C/C-S1, Table 4/S4; failed source 8024 and retained-label intervention |
| 13 | Full offline OOD evaluation | D1–D4; retain weak conditions and signed improvements, no new error-transition reconstruction |
| 14 | Clean matched closed loop | E/E-S1/E-S2, Table 5/S5; all shared failures and first-call latency outlier |
| 15 | Strong-contrast failure sequence | F plus saved seed-9101 raw/gate boundary pairs; clean/moderate six reached decisions, strong four, later phases explicitly unreached |
| 16 | Failure cases and limitations | Physical certification deficits, failed ACT/dwell evidence, scope and provenance limits; do not invent missing contact footage |
| 17 | Proposed paper figure/table package | Main/supplement inventory, full captions, hashes, and expected insertion sizes |
| 18 | Claims and non-claims | Claim ledger and Abstract-to-evidence map |
| 19 | Final manuscript structure and author decisions | v0.4 sections, declarations, citation caveats, numbered author-review questions |

5. **Render only after the next authorization.** Produce a distinct versioned author-review PDF, not a journal submission PDF; preserve v0.4. Export SVG figures with embedded/outlined fonts, embed saved images without enhancement, and paginate wide supplementary tables in readable blocks. No research runner is part of the build.
6. **Audit the actual PDF.** Check all pages at 100% insertion size, text/font extraction, figure raster fidelity, links/bookmarks, equation rendering, table row/header continuation, captions and cross-references, and no clipped/overlapping elements. Compare embedded scientific images and plotted values with the frozen manifests; do not assess contact certification visually. Inspect enlarged walkthrough/contrast grids without implying unseen motion.
7. **Hand off for author review.** Provide the explanatory PDF, its source and asset manifest, the compact manuscript, and an issue list. Ask for scientific/clarity feedback before journal-specific formatting. No submission, public release, or experiment is authorized by this plan.

## Verification and stop

The [v0.4 manuscript audit](manuscript-audit-v0.4.json) is the machine-readable verification record. It checks immutable-base bytes and modes, prior source inventories, new figure/table inputs and output hashes, complete supplementary numerical records, frozen title/hypothesis/contributions, Results values and permitted wording changes, declaration categories, reference anchors, links, and absence of unauthorized new paths or PDF outputs. The [verifier](scripts/verify_manuscript_v04.py) reads saved evidence only; it does not import or execute research runners or old publication generators. Integrity and structural checks supplement the separate scientific, caption, and visual reviews; they are not a guarantee of external validity, author approval, or PDF conversion fidelity.

This phase ends after verification, an exact-file commit, and push to private `research/main`. The next PDF phase is a proposal only.
