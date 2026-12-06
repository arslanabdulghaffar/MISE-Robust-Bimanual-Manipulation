# Journal analysis

Analysis materials for **MiSE: Evaluating Visual Monitoring and Recovery in Simulated Bimanual Table Setting**, prepared for submission to *Expert Systems with Applications*. The manuscript has not been represented as accepted or published.

## Reconstruct the reported results

Python 3.10 or newer is sufficient for the numerical checks. No simulator, tensor framework, checkpoint download, or model execution is needed.

```bash
python journal/code/check_release.py
```

Large CSV inputs are stored losslessly as `.csv.gz`. The check first restores them locally and verifies both compressed and original hashes.

This checks the retained source bindings, 3,600 D4 receipts, 19,600 D5 branch records, the separate 600-assignment D2 audit, source-paired effects, common-state diagnostics, training split assignments, and the two added descriptive tables. Repeated fitted models are averaged within source; they are not additional independent source environments.

## Rebuild the figures

Install NumPy, Matplotlib, and Pillow and make the Liberation Serif font available, then run:

```bash
python journal/code/build_visuals.py
```

The six figures are written under `journal/figures/`. The sequence uses twelve unchanged 256 × 256 captures and ends at the monitoring checkpoint, before final completion. Its D7 source is separate from the principal D4/D5 comparisons. Schematic tensor arrays are illustrative, not measured activations. Figure filenames preserve their earlier identifiers; use the generated `CAPTIONS.md` for final numbering.

The figure-generation versions used for the manuscript were Python 3.12.16, NumPy 2.3.5, Matplotlib 3.10.8, and Pillow 13.0.0. These describe analysis rendering, not the historical simulation environment. Font or library changes may affect rendering.

## Evidence and limitations

- `data/` contains the reported numerical tables. `T7_WRIST_PATHS.csv` is main Table 6; `S2_D5_FIXED_FITS.csv` is Supplementary Table S2.
- `review/design/` and `review/results/` contain source snapshots and reconstruction checks. Included numerical snapshots retain their original bytes and source hashes. The selected release omits three narrative development handoff reports; their numerical inputs remain included and the selected binding lists identify exactly what is checked.
- `provenance/` records target definitions, configuration differences, and image hashes. `SOURCE_SHA256.json` binds the released inputs. Generated outputs are excluded from this immutable-input manifest.
- Post-motion wrist validity labels come from matched forced-correction endpoints. Motion, authorization, and completion come from executed policy branches. The former are not continuous telemetry from every policy trajectory.
- Only 16 of 993 D4 second-call images had prior replay verification. Most historical weights, complete raw archives, continuous contact telemetry, and a complete historical runtime lockfile are unavailable in this release.
- D6/D7/D7b are development studies, with unsuccessful screens and unresolved outcomes retained. They do not establish a confirmed replacement policy.

These materials support numerical reconstruction, not full recreation of historical simulator experiments. The older runtime at the repository root must not be presented as the exact D4/D5 execution environment. The manuscript's disclosures and limitations remain authoritative.
