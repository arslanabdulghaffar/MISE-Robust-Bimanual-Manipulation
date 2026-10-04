# Quantitative and architecture figure visual QA — v0.5

All ten vector originals were rendered to PNG and visually inspected using the image viewer. This was a visual-content review, not an existence check. An independent publication-size check rejected the initial large-canvas drafts because reduction to 180 mm produced 4.4–6.6-point labels. All ten were therefore rebuilt at native 180 mm width with a minimum **8.5-point** text size, and each was visually re-inspected. Figures 1–8 are main-paper candidates; S1–S2 are supplementary. PDF page placement is a separate review because journal scaling can change readability. Sources, selectors and SHA-256 records accompany every figure. No robot photograph or simulated state was generated for these diagrams.

| Figure | Status | Visual and scientific checks |
| --- | --- | --- |
| 1: architecture | PASS | White 180 × 90 mm landscape (16:8; modest height increase from 16:7 to retain publication-size readability); requested neutral/green/blue/orange palette. Branching inference/control/evaluation layout rather than a single pipeline. Learned inputs feed the classifier; the B-only gate-RGB contrast transform is labeled before ResNet encoding, while the unchanged camera stream separately reaches deterministic execution. The evaluation-only dashed trace never feeds the gate. Title/body and return-arrow overlap in early renders were corrected. Recovery is explicitly fixed-score and bounded; online checking is distinguished from contact certification. |
| 2: task DAG | PASS | Seven nodes and exactly four prerequisite edges are visible. The separate lower schedule shows six authorization calls and concurrent drawer/mug stage. Gate labels initially collided with symbolic IDs; spacing was corrected and re-inspected. No serial execution arrow is misrepresented as a DAG dependency. |
| 3: progress semantics | PASS | RGB/text branches join the fusion block. Class 0, eligible/completed routes, missing positional encoding and the accepted phase-2/predicted-phase-1 example are explicit. No graph/history field enters the network. The lower caption bounds WAIT interpretation. |
| 4: recovery / physical severity | PASS | All five recovery conditions and all four physical severities retained. Axes include zero and 100%; archived marginal Wilson bars are visible. Data labels are clear of the x-axis after padding was increased. Separate seed populations and the joint-factor/registry confounds are stated. |
| 5: offline / closed-loop mismatch | PASS | All five fits retained in fixed order. The offline accuracy axis starts at zero with ticks through 100% and an upper plotting limit of 110% for label headroom; no score exceeds 100%. Checkpoint 2026 is highlighted without selection/exclusion. Closed-loop cells print counts, including 0/30. Strong first-veto counts have episode denominators. Colors and hatch patterns distinguish boundary categories in grayscale. |
| 6: invalid-state monitoring | PASS | B3 and B5 denominators remain separate. Each five-model row means identical per-model counts, not pooled predictions. All-continue and all-reject controls are visible; B5 camera cells explicitly N/A. Truth is fixed before continuation; no misleading arrow claims B3 and B5 are one serial intervention. No unavailable uncertainty is drawn. |
| 7: complete contrast replication | PASS | All ten per-fit effects and nominal Tango intervals displayed. The −100 pp endpoint is within the axis; zero-reference line and differing markers remain visible in grayscale. An initial legend/footer collision was corrected. Missing-control/amendment details remain in the self-contained caption/Table 7 rather than hidden in a pooled rate. |
| 8: cross-experiment synthesis | PASS | Three outcome paths have equal visual weight. Bounded-evaluation scope is the title. Actual invalidity and gate-only contrast are different columns and populations. No invented counterfactual suffix, safety guarantee or universal theorem appears. |
| S1: readiness / dwell | PASS | Readiness confusion (5001–5100) and intervention (7001–7100) populations are separately labeled. TP/FP/FN/TN are printed, not color-only. Dwell counts and the paired point/nominal A3 interval are legible. The primary p=.1796875 and nonconfirmation statement are conspicuous. |
| S2: complete offline OOD | PASS | All 25 conditions × five checkpoints retained. The color scale is 0–100%, not truncated to exaggerate near-ceiling differences. Every cell contains its numeric accuracy. The tall figure is appropriate for a full supplementary page; it must not be squeezed into a one-column inline thumbnail. |

## Layout decisions for author review

- Figures 5 and 7 intentionally repeat task-success and first-veto panels because both were explicitly requested. Figure 5 asks whether offline aggregate accuracy guarantees reached-boundary authorization; Figure 7 displays the complete paired statistical family. A final journal-space pass may consolidate these panels, but v0.5 preserves the requested separately auditable figures. This is an optional editorial consolidation, not a missing result.
- Wide diagrams and three-panel figures require full two-column width or landscape/full-page author-review placement. Tiny one-column reproduction would be unsuitable. Final PDF scaling is checked separately.
- Colors are redundant with numbers, textual roles, point markers or hatches. No inference depends on distinguishing red from green alone.
- Figures 1–3 and 8 are conceptual vector diagrams, not evidence of recorded robot states. Figures 4–7 and S1–S2 are deterministic projections of frozen numerical artifacts.
- Final native vector geometry is 180 mm wide; minimum text size was verified from actual PDF text spans as 8.5 points in every owned figure. Captions carry longer qualifications previously drawn as small figure footers. The architecture's 90 mm height is a readability-driven departure from an exact 16:7 aspect ratio, and the font hierarchy is adapted to publication width rather than retaining 12/14-point labels on an oversized canvas that would become unreadable after reduction.

## Table design review

| Table | Main / supplement | Width and interpretation |
| --- | --- | --- |
| 1 | Main | Three wrapped columns; explicit authority limitations. |
| 2 | Main | Six short columns; phase, node and DAG-needs denominators unambiguous. |
| 3 | Main | Six columns, twelve study groups; complete per-study provenance moved to S1 for readability, with an explicit pointer. |
| 4 | Main | Five columns; 100-trial recovery and severity blocks not pooled. Counts/intervals duplicate Figure 4 deliberately for exact numerical reading. |
| 5 | Main | Four columns; selected existing A3 intervals only. The complete condition panel is Figure S2 and assembled Table S5, avoiding an over-wide main table. |
| 6 | Main | Five columns; per-model panel counts, different valid/invalid denominators, and N/A are explicit. |
| 7 | Main | Nine columns and ten rows; requires full-page width or landscape treatment. Every model/contrast row is retained. Raw and adjusted p-values have distinct columns; interval status is explicit. |
| S1 | Supplement | Readable study cards instead of nested JSON dumps; exact full machine provenance remains in publication_values_v05.json. The historical one-checkpoint contrast study is labeled prior, not substituted for final B. |
| S2–S5 (source-builder filenames) | Supplement | Complete offline panel, all applicable Experiment-A comparator counts, previously stored A3 comparisons and rejected-class/legal-set table. Assembled table numbers are S5, S6, S4 and S8 respectively. No unapproved new aggregate estimator. |

The final supplement also contains closest-work Table S2, checkpoint/runtime Table S3, complete B Table S7, clean seed matrix S9 and signed recall table S10. See the consolidated [figure/table QA](FIGURE_VISUAL_QA.md) for all ten assembled supplementary numbers.

All historical inputs were byte-compared with HEAD `16166b661d4d593e43d005cb24e2e7f35fc6487f` before reading and SHA-checked after generation. Every uncertainty value is copied from archived analysis/publication data; the builder imports neither robot/model runtimes nor statistical-estimation code.
