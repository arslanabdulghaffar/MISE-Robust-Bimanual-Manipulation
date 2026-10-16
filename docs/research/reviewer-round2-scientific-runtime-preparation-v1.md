# Frozen scientific runtime preparation v1

Prepared 2026-10-16 UTC. **Runtime contract verified with synthetic checks;
scientific execution remains unauthorized.** Historical preparation and authority
files were not edited.

An isolated runtime now exists at
`/root/project/.mise-experiment-d-runtime-v1` on the project Ceph mount. Its root
is owner-only (`0700`). Use its `python` wrapper: the underlying venv interpreter
alone does not supply the extracted OSMesa library paths. Default Python and
annotation dependencies were not changed, and this work did not operate the
annotation service.

| Registered component | Verified isolated runtime |
| --- | --- |
| Python | 3.12.3 |
| Torch / TorchVision | 2.14.0+cu130 / 0.29.0+cu130 |
| Torch CUDA build / installed CUDA runtime package | 13.0 / 13.0.96 |
| NumPy / Pillow / PyYAML | 2.4.4 / 12.2.0 / 6.0.3 |
| MuJoCo / backend | 3.13.0 / OSMesa |

The registered package comparison strips the Torch build suffix. Exact Linux
CPython 3.12 wheels were checked against [official PyPI metadata](https://pypi.org/project/torch/2.14.0/)
and the [PyTorch CUDA 13.0 index](https://download.pytorch.org/whl/cu130/torch/).
The [availability record](../../eval/research/reviewer_round2_scientific_runtime_package_availability_v1.json)
retains publisher URLs and SHA256 values for all six pinned packages.

## Installation and reproducibility

[Python 3.12.3 source](https://www.python.org/downloads/release/python-3123/)
was downloaded from Python.org. Its SHA256 matched the digest in the publisher's
Sigstore document; cryptographic signature verification was not performed.
Configure, `nice -n 10 make -j4`, and prefix-local `make altinstall` succeeded.
The resulting interpreter created a separate venv. Pip used official sources,
binary wheels, no cache, and an installation report; `pip check` passed.

The [top-level inputs](../../eval/research/reviewer_round2_scientific_runtime_requirements_v1.txt)
preserve the frozen versions. The [complete resolved wheel lock](../../eval/research/reviewer_round2_scientific_runtime_lock_v1.txt)
pins 39 packages by URL and SHA256 with `--require-hashes`; Python's bundled
bootstrap pip is 24.0. Official dependency ranges selected CUDA toolkit
13.0.3.0, CUDA bindings 13.4.4 and nvJitLink 13.4.92. These are recorded as the
newly resolved dependency closure, without claiming an identical unrecorded
historical closure. No frozen top-level version was substituted.

Debian Bullseye `libosmesa6`, `libosmesa6-dev`, and `libglapi-mesa`
20.3.5-1+deb11u1, LLVM 11.0.1-2, and Z3 4.8.10-1 were SHA256 checked and
extracted into the runtime's `sysroot`; no system packages or loader settings
were changed. The current mirror returned 404 for archived packages, so the
same versions and hashes were obtained from the [official Debian archive](https://archive.debian.org/debian-security/pool/updates/main/m/mesa/).
All OSMesa runtime dependencies resolved. The development package supplies the
unversioned discovery link; a full native development-header environment is
not claimed.

The wrapper sets the local library paths, OSMesa backend and one-thread numeric
settings, and routes XDG, Torch, Triton and Mesa caches into this prefix. Full
commands, logs, native-package receipts, pip report, Python source and build
outputs remain in the prefix. The [provisioning manifest](../../eval/research/reviewer_round2_scientific_runtime_provisioning_v1.json)
binds their paths and hashes, the wrapper and interpreter, and both requirements
files. Reproduction requires a fresh dedicated prefix, the recorded Python
source/native packages, and the complete wheel lock; it must retain the same
isolation and storage checks.

## Verification limits and storage

An audit guard prohibited repository file opens, `mise` imports and checkpoint
file access during the synthetic probe. Exact imports/versions passed. The
H100 NVL MIG 3g.47gb reported capability 9.0, native BF16 support and
49,480,335,360 bytes free of 49,794,777,088 bytes at the observation. An empty
16 by 16 `mujoco.GLContext` initialized OSMesa, cleared its framebuffer and
returned 1,024 readback bytes without an OpenGL error. The recorded renderer is
Mesa 20.3.5 llvmpipe with LLVM 11.0.1. The final wrapper passed again after
cache routing was added.

No scientific scene or model was loaded; no simulation step, inference,
training, recollection, episode, or scientific effect analysis ran. This checks
runtime availability and an empty graphics context, not scientific numerical
equivalence or a complete episode. GPU availability is not a reservation.

Before provisioning, available space exceeded a conservative 40 GB installation
and build allowance. A bounded metadata scan of only the new prefix measured
**6,910,431,928 apparent bytes** and **6,922,084,352 allocated bytes**, across
44,778 regular files. This includes the venv, interpreter, native libraries,
retained build/download files and then-existing receipts. It is a metadata
measurement, not an immutable backup snapshot. The earlier research/private
capacity scan was not repeated.

This prefix is outside the earlier 123,816,747,586-byte retained research
baseline. Include it in the excluded-material allowance of the
[v2 backup plan](reviewer-round2-d2-access-backup-readiness-v2.md), without double
counting. Two full generations with 25% margin, that baseline, the planned
25 GB D2 allowance and this runtime require at least **389,317,948,785 bytes**
before other private/new material. A provisional 500 GB quota then leaves
44,272,820,486 bytes for that other material under the same formula. Actual
quota/reservation, destination, custody, private scope, backup and restore remain
unverified. Shared Ceph free space is not independent backup evidence.

Annotation freeze, suitable custody, backup/restore, reserved resources,
explicit scientific authorization and the required committed/pushed/live-remote
authority verification remain separate gates. The historical pending YAML
retains its original readiness values; this additive report grants no execution
permission.
