# MiSE: Simulated Bimanual Manipulation

MiSE uses two simulated SO-101 arms in MuJoCo to perform a table-setting task. Programmed, camera-guided manipulation skills generate the motion. Earlier learned components estimate task progress and gate skill execution; they do not generate the complete motor trajectory.

## Repository scope

This repository contains the earlier demonstration runtime, historical experiment tools, and retained development records. The current journal manuscript and its later monitoring-and-recovery analysis were prepared separately. That analysis package has not yet been fully mirrored here.

The earlier language-conditioned progress classifier, ten-seed demonstration, and OpenVINO benchmarks must not be presented as the later journal evaluation. Prepared-input model inference timings do not measure end-to-end task latency. Historical manuscript drafts under `paper/` are superseded and do not represent an accepted publication.

## Demonstration videos

| View | Video | Encoded dimensions | Frame rate | Frames |
|---|---|---:|---:|---:|
| Overhead | [top.mp4](docs/evidence/videos/top.mp4) | 720 × 720 | 2 fps | 277 |
| Arm A side | [side_a.mp4](docs/evidence/videos/side_a.mp4) | 384 × 384 | 2 fps | 276 |
| Arm B side | [side_b.mp4](docs/evidence/videos/side_b.mp4) | 384 × 384 | 2 fps | 276 |
| Arm A wrist | [wrist_a.mp4](docs/evidence/videos/wrist_a.mp4) | 384 × 384 | 2 fps | 276 |
| Arm B wrist | [wrist_b.mp4](docs/evidence/videos/wrist_b.mp4) | 384 × 384 | 2 fps | 276 |

These properties were inspected in the stored video files. They are low-frame-rate demonstration recordings, not smooth 1280 × 720 video or streams with identical frame counts. Encoded dimensions alone do not establish native capture resolution. The clips illustrate the earlier system and do not validate the later journal's aggregate results.

## Run the earlier simulation

Use Python 3.12 and the pinned installation constraints. Linux headless rendering also requires OSMesa.

```bash
git clone --recurse-submodules https://github.com/arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation.git
cd MISE-Robust-Bimanual-Manipulation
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

## Repository contents

| Location | Contents |
|---|---|
| `src/`, `scripts/`, `configs/`, `eval/` | Earlier simulation implementation and historical experiment tools |
| `tests/`, `.github/workflows/` | Regression checks and continuous integration |
| `docs/evidence/` | Retained demonstration and hardware evidence |
| `docs/research/`, `artifacts/research/` | Dated protocols, internal reviews, and historical records |
| `paper/` | Superseded manuscript drafts and figure versions |

Internal review notes record development decisions; they are not evidence of external journal peer review or acceptance. Historical numerical records and failures remain unchanged.

The repository is private. Reviewer access must be arranged before its URL can serve as an accessible code/data release. A project-wide reuse licence and archival DOI have not yet been assigned; upstream robot assets retain their own terms. This repository is not yet a complete reproduction package for the later journal experiments.
