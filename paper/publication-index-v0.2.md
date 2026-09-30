# MISE publication package v0.2

This is a manuscript and publication-asset release derived from frozen research HEAD `c9e89153fe4fcde1afa4720f800f681efcbad108` ("Draft frozen journal Introduction Related Work and Method"). It adds no experiments, model inference, training, simulator rendering, or changed research outcomes. The title, hypothesis, contributions, terminology, and manuscript Sections 1–3 are retained from v0.1.

Start with the [manuscript source](mise-manuscript-v0.2.md), [complete source inventory](publication-sources-v0.2.json), and [package audit](publication-audit-v0.2.json). The inventory is the exhaustive path-and-hash allowlist; it associates each frozen source with its asset uses, exact field selectors, sample units, and transformations. Each asset also has its own provenance manifest. The audit does not replace scientific review or certify external validity.

## Manuscript scope

The frozen title is **MISE: A Simulation Study of Constrained Vision–Language Progress Gating for Bimanual Manipulation**. The source retains Introduction, Related Work, and Method, and adds:

- Section 4, Experimental Setup: simulation/robot/task/scoring, gate architecture and trajectory splits, recovery and handoff interventions, offline and closed-loop protocols, statistics, compute, and provenance.
- Section 5, Results: nine question-led subsections addressing recovery, physical robustness, handoff/readiness, fixed-split VLA reproducibility, fresh VLA generalization, offline OOD, clean closed-loop integration, targeted contrast failure, and runtime.
- Six draft tables; placement notes and captions for seven generated evidence figures and two manual architecture figures; additional internal evidence notes N1–N9.

No final Abstract, Discussion, or Conclusion is included. Results are numbered 5.1–5.9 so that the existing Method remains Section 3 and Experimental Setup becomes Section 4.

## Programmatic evidence figures

Every figure has editable SVG, one-page PDF, 240-dpi PNG preview, and a versioned provenance JSON. For image-containing figures, "editable SVG" describes the vector layout/text; the original saved raster observations remain embedded raster data. No replacement scene images were synthesized.

| Figure | Scientific role | Vector source | PDF | Preview | Exact provenance |
| --- | --- | --- | --- | --- | --- |
| A | Matched recovery changes, candidate restrictions, severity degradation, exclusive failures | [SVG](figures/v0.2/figure-a-recovery.svg) | [PDF](figures/v0.2/figure-a-recovery.pdf) | [PNG](figures/v0.2/figure-a-recovery.png) | [JSON](figures/v0.2/figure-a-recovery.provenance.json) |
| B | Selected handoff mechanisms, readiness distributions/threshold, confusion, failed dwell confirmation | [SVG](figures/v0.2/figure-b-handoff.svg) | [PDF](figures/v0.2/figure-b-handoff.pdf) | [PNG](figures/v0.2/figure-b-handoff.png) | [JSON](figures/v0.2/figure-b-handoff.provenance.json) |
| C | Five-model fixed/fresh comparison, trajectory variation, bounded modality interventions | [SVG](figures/v0.2/figure-c-vla-generalization.svg) | [PDF](figures/v0.2/figure-c-vla-generalization.pdf) | [PNG](figures/v0.2/figure-c-vla-generalization.png) | [JSON](figures/v0.2/figure-c-vla-generalization.provenance.json) |
| D | Native-parameter offline shifts, individual-model variation, signed class/trajectory loss | [SVG](figures/v0.2/figure-d-offline-ood.svg) | [PDF](figures/v0.2/figure-d-offline-ood.pdf) | [PNG](figures/v0.2/figure-d-offline-ood.png) | [JSON](figures/v0.2/figure-d-offline-ood.provenance.json) |
| E | Matched seed outcomes, authorization routes, success intervals, actual all-call latency | [SVG](figures/v0.2/figure-e-clean-closed-loop.svg) | [PDF](figures/v0.2/figure-e-clean-closed-loop.pdf) | [PNG](figures/v0.2/figure-e-clean-closed-loop.png) | [JSON](figures/v0.2/figure-e-clean-closed-loop.provenance.json) |
| F | Exact clean/moderate/strong saved gate inputs and the phase-4 rejection boundary | [SVG](figures/v0.2/figure-f-contrast-boundary.svg) | [PDF](figures/v0.2/figure-f-contrast-boundary.pdf) | [PNG](figures/v0.2/figure-f-contrast-boundary.png) | [JSON](figures/v0.2/figure-f-contrast-boundary.provenance.json) |
| G | Only the preselected seed-9001/model-2026 saved qualitative sequence | [SVG](figures/v0.2/figure-g-task-montage.svg) | [PDF](figures/v0.2/figure-g-task-montage.pdf) | [PNG](figures/v0.2/figure-g-task-montage.png) | [JSON](figures/v0.2/figure-g-task-montage.provenance.json) |

Figures A/B additionally provide plotted-data JSON and standalone caption notes. Full captions for all figures are in the manuscript and/or asset provenance. Figure F embeds unchanged native 256×256 images; Figure G embeds unchanged 768×768 saved visualizations. These publication scripts do not invoke the simulator. Initial and phase-1 montage frames share the same pixels/state/time, explicitly labeled as an authorization-only transition.

## Draft tables

| Table | Purpose | Markdown | Full precision | Exact provenance |
| --- | --- | --- | --- | --- |
| 1 | Learned/deterministic/evaluation roles and authority boundaries | [Table](tables/v0.2/table-1-roles.md) | [JSON](tables/v0.2/table-1-roles.json) | [Manifest](tables/v0.2/table-1-roles.provenance.json) |
| 2 | Recovery and candidate-registry ablation, paired transitions/tests | [Table](tables/v0.2/table-2-recovery.md) | [JSON](tables/v0.2/table-2-recovery.json) | [Manifest](tables/v0.2/table-2-recovery.provenance.json) |
| 3 | Severity outcomes and complete exclusive failure accounting | [Table](tables/v0.2/table-3-robustness.md) | [JSON](tables/v0.2/table-3-robustness.json) | [Manifest](tables/v0.2/table-3-robustness.provenance.json) |
| 4 | Fixed/fresh populations, all five classifier metrics and diagnostic endpoints | [Table](tables/v0.2/table-4-vla.md) | [JSON](tables/v0.2/table-4-vla.json) | [Manifest](tables/v0.2/table-4-vla.provenance.json) |
| 5 | Separate clean/contrast environment blocks and all prespecified paired tests | [Table](tables/v0.2/table-5-closed-loop.md) | [JSON](tables/v0.2/table-5-closed-loop.json) | [Manifest](tables/v0.2/table-5-closed-loop.provenance.json) |
| 6 | Optional historical Intel/OpenVINO component timing only | [Table](tables/v0.2/table-6-intel.md) | [JSON](tables/v0.2/table-6-intel.json) | [Manifest](tables/v0.2/table-6-intel.provenance.json) |

Tables carry exact denominators, interval estimates, and paired tests; figures expose patterns, distributions, and mechanisms. Repeated headline numbers are intentional cross-references to the same data, not additional samples. Figure-only distribution panels and table-only inferential details avoid wholesale duplication. Tables 3/6 and the Table 4 supplement may need landscape or supplementary placement.

## Manual draw.io deliverables

[Detailed specifications](drawio-specifications-v0.2.md) cover Figure 1 (full system architecture) and Figure 2 (validated DAG and registered execution structure). They include exact boxes/nodes, arrows, text, grouping, role colors, positions/dimensions, aspect recommendations, and captions. [Specification provenance](drawio-specifications-v0.2.provenance.json) links the architectural facts to frozen source symbols and recorded decisions. No final raster architecture diagram or fabricated editable draw.io file is supplied; manual recreation is intentionally left to the author.

## Principal frozen numerical sources

The following groups identify the central numerical records, not an alternative to the exhaustive [machine-readable inventory](publication-sources-v0.2.json). That inventory also lists protocols, implementation sources, audit records, all individual episode/image inputs, and the preserved archive. Paths are repository-relative.

- Recovery / Figure A / Tables 2–3: `artifacts/research/recovery_comparison_100.json`, `recovery_candidate_ablation_100.json`, `robustness_severity_100.json`, `perception_visibility_ceiling_100.json`, `fork_recovery_trace.json`, and `handoff_trace.json` (all six are under `artifacts/research/`).
- Handoff / Figure B: `artifacts/research/handoff_proprioception_dev_2x.json`, `handoff_readiness_confirm_100.json`, `handoff_readiness_confirm_summary.json`, `handoff_stability_dwell_dev_20.json`, `handoff_stability_dwell_dev_20_analysis.json`, `handoff_dwell_confirm_100.json`, and `handoff_dwell_confirm_100_analysis.json`; thresholds/protocols are under `eval/research/`. The manuscript also retains `artifacts/research/handoff_gate_dev_20.json` and `fork_recovery_dev_10.json` as negative development records.
- Offline VLA / Figures C–D / Table 4: `artifacts/research/vla_five_seed_reproducibility.json`, `vla_fresh_holdout_five_seed.json`, `vla_ood_five_seed.json`, `vla_split_audit.json`, and `vla_fresh_holdout_audit.json`, with corresponding frozen protocols and audit notes. Saved aggregate data supply Figure D; no model inference or reconstructed clean per-record predictions are needed.
- Clean closed loop / Figure E / Table 5: `artifacts/research/vla_closed_loop_50.json`, `vla_closed_loop_50_analysis.json`, `vla_closed_loop_final_audit.json`, and the manifest-listed 350 files in `artifacts/research/vla_closed_loop_50_episodes/`. Figure E uses retained individual call timings.
- Contrast / Figure F / Table 5: `artifacts/research/vla_closed_loop_contrast.json`, `vla_closed_loop_contrast_analysis.json`, `vla_closed_loop_contrast_final_audit.json`, the 120 files in `artifacts/research/vla_closed_loop_contrast_episodes/`, and exact native image/manifest records under `artifacts/research/vla_closed_loop_contrast_visualization/seed_9101/`.
- Montage / Figure G: `artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json`, its image files, and `artifacts/research/vla_closed_loop_50_episodes/seed_9001_vla_2026.json`. The provenance individually hashes each displayed or integrity-checked image.
- Optional Intel / Table 6: `docs/evidence/intel/intel_vla_openvino_benchmark.json`, `artifacts/models/vla_planner_v1/openvino/model_manifest.json`, and `scripts/benchmark_vla_intel.py`. These concern the legacy classifier, not the corrected models.
- ACT negative evidence / manuscript: `artifacts/eval/full_task_smoke_63000.json`, `full_task_v2_smoke_63000.json`, saved training text records enumerated in `artifacts/research/paper_evidence_archive_manifest.json`, and `docs/evidence/learned-act-context-validation.json`. The archive resolves numerical-file availability, not missing historical evaluated-checkpoint bindings.

## Publication-only regeneration and verification

Run from the repository root in the recorded publication environment. These commands only read frozen source bytes and generate this version's publication outputs; they do not launch robotics programs, train/evaluate models, or edit result artifacts.

```bash
python3 -B paper/scripts/build_roles_table_v02.py
python3 -B paper/scripts/build_recovery_assets_v02.py
python3 -B paper/scripts/build_vla_assets_v02.py
python3 -B paper/scripts/build_closed_loop_assets_v02.py
python3 -B paper/scripts/verify_publication_v02.py
```

The build scripts require Python 3 with Matplotlib, NumPy, Pillow, and PyYAML; the verifier also uses pypdf and markdown-it-py. The helper compares each frozen input with `git show c9e8915:<path>` before reading it. Publication output targets are versioned and guarded against overwriting files present at the frozen research commit. Regeneration byte identity is specific to the recorded font/library environment, not a promise of identical rendering on every platform.

## Review gates before further writing

1. Review all SVG/PDFs at the selected journal's final column/page dimensions. Figure D is a dense large vector plate: split it or move panels to the supplement rather than shrinking labels. Keep zero-based rate axes or explicitly labeled narrow metric scales; preserve signed improvement/loss heatmaps.
2. Recreate and inspect the two draw.io diagrams. Verify the distinction between the four actual DAG edges and the specialized schedule, six authorization calls, phase-end verification, and no privileged-evaluator feedback path. Recovery/readiness and learned authorization must remain separate.
3. Check scientific framing: clean matching is not benefit/equivalence; 30 strong-contrast stops mean 29 additional failures; readiness discrimination is not confirmed dwell efficacy; selected traces are not population prevalence; model/frame counts are not independent environment counts.
4. Retain failed source trajectories, failed dwell confirmation, ACT smoke failures and checkpoint-binding limitations. Do not promote legacy Intel timing into corrected-model accuracy or real-robot throughput. The montage illustrates a preselected successful episode and cannot establish contact mechanics.
5. Choose main-paper versus supplementary placement for duplicated headline estimates, Table 4 diagnostic detail, dense failure accounting, and optional deployment context. Convert internal M/N provenance labels to the venue's supplement/reproducibility style only after preserving their exact source mapping.

No new literature claims or citations were added to the frozen Introduction/Related Work/Method. Phase-7 QA corrected ambiguous contrast-accuracy-versus-loss wording and old prose rounding for fresh macro-F1 model SD (0.012458 pp rounds to 0.012, not 0.013); seed-42 fresh macro recall rounds to 96.330%. Frozen source artifacts were not edited to repair presentation issues. Discussion, Conclusion, and Abstract await the author's next instruction.
