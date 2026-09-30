# Useful-veto CUDA preflight: resumed identity verification

## Scope and preserved failed attempt

The author approved Experiment A and then explicitly requested resumption after
shutdown. Repository and private `research/main` were both verified at
`a5ead0b2bb27dc0f6733db43ad03d5c94a2b0b4d`, with no tracked/index modifications.
No image-only training directory, final study protocol, or study collection was
present. Six unrelated untracked files were neither opened nor staged.

The original [preflight](../../artifacts/research/useful_veto_preflight.json)
failed **before model construction, forward execution, or an optimizer step**.
Torch reported the parent GPU UUID through its device properties; the original
instrumentation incorrectly required that field to equal the MIG-instance UUID.
This was an identity-verification failure, not observed nondeterminism.
The report, v1 script, authorization and tests are preserved without edits.

The new [v2 authorization](../../eval/research/useful_veto_training_authorization_v2.yaml)
binds the earlier report/script/authorization hashes and the resumed author
instruction. The [v2 preflight](../../scripts/preflight_useful_veto_v2.py) changes
only identity verification and versioned provenance/output paths. The CUDA
driver's `cuDeviceGetUuid_v2` must match the exact intended MIG compute instance;
the legacy driver UUID must match its exact physical parent. The Torch property
must agree with one of those independently verified identifiers. Parent-only
acceptance is prohibited. This follows NVIDIA's documented MIG-aware
[CUDA Driver API](https://docs.nvidia.com/cuda/archive/12.2.2/cuda-driver-api/group__CUDA__DEVICE.html).

## Verified result

The [v2 report](../../artifacts/research/useful_veto_preflight_v2.json) passed both
fresh-process synthetic replicas in 30.826 seconds total. Each uses 234 synthetic
native RGB images, batch sizes 128 and 106, seed 2026, two seeded loader workers,
and two optimizer updates. These are fixture updates, **not comparator fits**.

Both replicas verified the frozen 11,376,198-parameter image-only architecture,
local SHA-pinned ImageNet weights, BF16 forward/backward and fused AdamW steps,
finite gradients/outputs/parameters, nonzero parameter updates, FP32 evaluation,
BF16 runtime prediction, and strict checkpoint tensor/buffer/metadata reload.
The complete deterministic fingerprints of model state, optimizer state,
outputs, RNGs, environment and authorization agree exactly across processes.
Serialized checkpoint ZIP bytes and wall-clock timings are not required equal.

Environment: Python 3.12.3; NumPy 2.4.4; Torch 2.14.0+cu130;
Torchvision 0.29.0+cu130; Pillow 12.2.0; CUDA build 13.0; cuDNN 92400;
H100 NVL MIG 3g.47gb, 49,794,777,088 accessible bytes and 60 SMs. The report
records exact parent/MIG UUIDs, driver versions, numerical settings and hashes.
The unchanged deterministic/BF16/FP32 training recipe is not amended.

Ten pure/mock preflight tests pass, including rejection of the wrong MIG, parent,
Torch identity, parent-child mapping, device family and compute capability.
Independent source review found no scientific recipe change. This synthetic
check is not proof of every future run's reproducibility or a monitoring result.

The new guarded five-fit launcher, held-out evaluator and shared verification
module also pass eleven pure/mock tests. They require committed, exact preflight,
authorization, implementation and input-manifest bytes before fitting. The
previously local-only original `data/vla_planner_v1/records.jsonl` (2.5 MB) and
`metadata.json` are archived unchanged in the pre-training commit; their hashes
remain the original `15d5e6...ff82` and `41d004...5e91`. Dataset images, splits,
labels and training recipe are not changed. A partial prior fit blocks execution;
a verified complete fit is retained without repetition. The held-out evaluator
requires all five selected checkpoints to be sealed and reproduces all five
validation confusions before reading any test image.

## Remaining execution gates

Commit the preflight environment/configuration and verified launcher before any
fit. Train every seed 42, 123, 2026, 3407 and 7777 without retuning or best-seed
selection. Evaluate held-out images only after all five selected checkpoints
are sealed. Commit and push the final execution protocol before constructing
any study environment. Preserve all 50 assigned sources and all missingness;
seal physical truth and blinded native-RGB annotations before study inference.
Experiments B and C remain prohibited.
