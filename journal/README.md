# Journal analysis

Analysis materials for **MiSE: A Paired Evaluation of Visual Monitoring and Recovery After a Simulated Bimanual Handoff**, prepared for *Future Generation Computer Systems*. The manuscript cites revision `1140fb6` for its experimental records. The updated instructions and scripts below use those same records.

## Reconstruct the reported results

Python 3.10 or newer is sufficient for the numerical checks. No simulator, tensor framework, checkpoint download, or model execution is needed.

```bash
python journal/code/check_release.py
```

Large CSV inputs are stored losslessly as `.csv.gz`. The check first restores them locally and verifies both compressed and original hashes.

This checks the retained source bindings, 3,600 D4 receipts, 19,600 D5 branch records, the separate 600-assignment D2 audit, source-paired effects, common-state diagnostics, training split assignments, and the two added descriptive tables. Repeated fitted models are averaged within source; they are not additional independent source environments.

## Reconstruct Table 8

Run `python journal/fgcs/stages.py` from the repository root. It prints the eight rows of Table 8 as CSV, using the archived D5 policy summaries. Immediate authorizations equal assigned branches minus requested corrections. Subtract immediate authorizations from total authorizations to obtain permissions granted after motion. In the wrist condition, 375 of 478 unsuccessful M4 branches ended before motion completion.

## Rebuild the manuscript figures

Install NumPy, Matplotlib, Pillow and the Liberation Sans and Liberation Serif fonts. From the repository root run:

```bash
python journal/sequence/build_sequence.py
python journal/fgcs/arch.py
python journal/fgcs/correction.py
python journal/fgcs/plot.py
```

Figure 1 is written to `journal/sequence/MISE_Execution_Sequence_Preview.pdf`. The twelve unchanged frames show a D7 example up to the monitoring checkpoint. Figures 2 through 6 are written to `journal/figures/fgcs/`. Tensor arrays in the diagrams are schematic. The plotted counts and intervals come from the tables in `journal/data/`. The older `code/build_visuals.py` produces the previous layouts and numbering.

## Evidence and limitations

- `data/` contains the reported numerical tables. `T7_WRIST_PATHS.csv` is main Table 6; `S2_D5_FIXED_FITS.csv` is Supplementary Table S2.
- `review/design/` and `review/results/` contain source snapshots and reconstruction checks. Included numerical snapshots retain their original bytes and source hashes. The selected release omits three narrative development handoff reports; their numerical inputs remain included and the selected binding lists identify exactly what is checked.
- `provenance/` records target definitions, configuration differences, and image hashes. `SOURCE_SHA256.json` binds the released inputs. Generated outputs are excluded from this immutable-input manifest.
- Post-motion wrist validity labels come from matched forced-correction endpoints. Motion, authorization, and completion come from executed policy branches. The former are not continuous telemetry from every policy trajectory.
- Only 16 of 993 D4 second-call images had prior replay verification. Most historical weights, complete raw archives, continuous contact telemetry, and a complete historical runtime lockfile are unavailable in this release.
- D6/D7/D7b are development studies, with unsuccessful screens and unresolved outcomes retained. They do not establish a confirmed replacement policy.

These materials support numerical reconstruction, not full recreation of historical simulator experiments. The older runtime at the repository root must not be presented as the exact D4/D5 execution environment. The manuscript's disclosures and limitations remain authoritative.
