# MiSE: A Paired Evaluation of Visual Monitoring and Recovery After a Simulated Bimanual Handoff

MiSE studies when a visual monitor should permit a robot task to continue or request a bounded correction. The system uses two simulated SO-101 arms in MuJoCo, with programmed manipulation skills and existing controller recovery. It does not generate the full motor trajectory with a learned vision-language-action policy.

This repository contains the **journal analysis** and the **earlier demonstration runtime**. Start with [the journal package](journal/README.md) for the manuscript's results. Earlier demonstrations and historical manuscript drafts are retained separately and must not be substituted for those results.

## Main findings

| Study | Retained finding |
|---|---|
| D4 frozen monitor | The monitor stopped all 929 branches in which correction restored the evaluated prerequisites. These branches involved 94 distinct sources. |
| D5 mild disturbance | M4 recovery and its matched direct-head control each completed 96.0% of branches, compared with 97.75% for scheduled execution with existing recovery. Equal observed outcomes do not establish equivalence. |
| D5 wrist disturbance | M4 recovery completed 22/500 branches (4.4%). The deterministic history rule completed 91/100 episodes and the scheduled controller completed 94/100. The paired analysis treats sources, not repeated fits, as the sampling units. |

The principal evidence concerns one simulated task, scene, embodiment, and decision boundary. It does not establish real-robot performance, a general safety guarantee, or learned superiority over the capable executor. The D5 heads use images, jaw measurements, and stage information; they have no language input.

## Reproduce the analysis

```bash
git clone https://github.com/arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation.git
cd MISE-Robust-Bimanual-Manipulation
python journal/code/check_release.py
```

The numerical checks use only the Python standard library. [Journal instructions](journal/README.md) cover figure generation, source hashes, table mappings, and missing historical assets. The analysis package does not claim to recreate the complete original simulation or training environment.

## Demonstration videos

The earlier demonstration has an [overhead view](docs/evidence/videos/top.mp4), [arm-A side view](docs/evidence/videos/side_a.mp4), [arm-B side view](docs/evidence/videos/side_b.mp4), [arm-A wrist view](docs/evidence/videos/wrist_a.mp4), and [arm-B wrist view](docs/evidence/videos/wrist_b.mp4).

The stored overhead video is 720 × 720 at **2 fps**; the other four are 384 × 384 at **2 fps**. The overhead file has 277 frames and the others 276. These are low-frame-rate demonstration recordings, not smooth 1280 × 720 video or identical-frame-count synchronized streams. Pixel dimensions alone do not establish native capture resolution. See [the inspected metadata](docs/evidence/video-metadata.json). They illustrate the earlier system and do not validate the D4/D5 aggregate results.

## Run the earlier simulation

Use Python 3.12 and the pinned installation constraints. Linux headless rendering also requires OSMesa. The source submodule is fixed by the repository's Git entry.

```bash
git submodule update --init --recursive
python -m pip install -c constraints.txt -e '.[test]'
python scripts/build_scene.py
MUJOCO_GL=osmesa python -m mise.cli full --seed 1001 --recovery-mode adaptive
```

For the web console:

```bash
cd web
npm ci
npm run build
cd ..
MUJOCO_GL=osmesa python -m mise.cli serve --host 127.0.0.1 --port 8000
```

The earlier language-conditioned progress classifier and OpenVINO experiments are historical components. Their demonstration scores and prepared-input inference timings are not the journal's D5 outcomes or end-to-end deployment latency. The [study map](docs/STUDY_MAP.md) explains the distinction.

## Repository map

| Location | Contents |
|---|---|
| `journal/` | Current manuscript analysis, retained records, table checks, and figures |
| `src/`, `scripts/`, `configs/`, `eval/` | Earlier simulation implementation and historical experiment tools |
| `tests/`, `.github/workflows/` | Regression checks and continuous integration |
| `docs/evidence/` | Retained demonstration and hardware evidence |
| `docs/research/`, `artifacts/research/` | Dated protocols, internal reviews, and historical records |
| `paper/` | Superseded manuscript drafts and figure versions |

The target journal is *Future Generation Computer Systems*. The manuscript cites revision `1140fb6` for the underlying records. The current [analysis instructions](journal/README.md) include the revised figure scripts and Table 8. A project-wide reuse licence and archival DOI have not yet been assigned. Upstream robot assets retain their own terms. The [analysis files and scripts for the manuscript](https://github.com/arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation/tree/7adb8c58797dcc38fccd63240cb2d268a53491b9/journal) are publicly accessible.
