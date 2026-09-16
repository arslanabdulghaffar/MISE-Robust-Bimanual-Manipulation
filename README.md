# MISE — Multi-modal Instruction to Skill Execution

<p align="center">
  <strong>Vision-language bimanual manipulation with learned progress gating, dependency-aware execution, adaptive recovery, and Intel OpenVINO deployment.</strong>
</p>

MISE is a simulated bimanual manipulation system built around two SO-101 robot arms in MuJoCo. A natural-language instruction and RGB observation are processed by a task-specific learned vision-language model that estimates task progress and gates the next validated skill. A dependency graph then enforces legal execution order and resource constraints, while camera-guided physical skills perform the manipulation and a recovery supervisor handles detected failures.

The main demonstration executes:

> **“Set the table.”**

The task includes parallel two-arm activity, drawer interaction, plate and utensil manipulation, a physical spoon handoff between arms, camera-based verification, and automatic adaptive recovery.

---

## System Architecture

![MISE System Architecture](docs/images/mise_architecture.png)

**Final execution stack**

```text
Language + RGB
    ↓
Learned VLA progress / skill gate
    ↓
Validated dependency graph
    ↓
Camera-guided bimanual physical skills
    ↓
Verification + adaptive recovery
```

The learned component is a **task-specific vision-language progress/skill gate**. The low-level full-task motor execution remains a validated camera-guided controller; MISE does **not** claim that the complete table-setting trajectory is generated end-to-end by a learned policy.

---

## Demo Evidence

### Full multi-camera execution

The same successful full-task run is retained from five synchronized camera views:

| View | Video |
|---|---|
| Overhead | [top.mp4](docs/evidence/videos/top.mp4) |
| Arm A side | [side_a.mp4](docs/evidence/videos/side_a.mp4) |
| Arm B side | [side_b.mp4](docs/evidence/videos/side_b.mp4) |
| Arm A wrist | [wrist_a.mp4](docs/evidence/videos/wrist_a.mp4) |
| Arm B wrist | [wrist_b.mp4](docs/evidence/videos/wrist_b.mp4) |

For a quick review, start with the **overhead view**. The side and wrist views provide additional evidence for contact, handoff, and object placement.

---

## What the Full Task Does

The validated task graph contains seven symbolic task nodes:

1. **Arm A opens the drawer**
2. **Arm A places the plate**
3. **Arm A retrieves the spoon**
4. **Arm A physically hands the spoon to Arm B**
5. **Arm B places the spoon on the right**
6. **Arm A places the fork on the left**
7. **Arm B places the mug in the upper-right**

Nodes 1 and 7 execute in parallel because they use independent arm/object resources.

A representative successful execution therefore completes in the order:

```text
[1, 7, 2, 3, 4, 5, 6]
```

---

## Final Validation Snapshot

### VLA-guided full-task evaluation

The final VLA-guided system was evaluated on the predeclared fixed seeds `1001–1010`.

| Metric | Result |
|---|---:|
| Full-task success | **10 / 10** |
| Successful runs using adaptive recovery | **8 / 10** |
| VLA decisions across the suite | **60** |
| Physical spoon handoff | **Verified** |
| Parallel drawer + mug execution | **Verified** |
| Camera-based final verification | **Enabled** |

The fixed-seed suite validates the declared task and randomization envelope; it is not presented as unrestricted real-world generalization.

---

## Learned Vision-Language Progress / Skill Gate

The VLA planner uses:

- RGB scene input
- natural-language instruction
- ResNet-18 visual encoder
- learned text embeddings
- multimodal feature fusion
- seven output classes

The seven classes correspond to:

```text
0  WAIT_OR_BLOCKED
1  Drawer + Mug (parallel phase)
2  Place Plate
3  Retrieve Spoon
4  Hand Off Spoon (A → B)
5  Place Spoon (right)
6  Place Fork (left)
```

### Dataset

The bounded VLA dataset contains:

| Split / statistic | Count |
|---|---:|
| Unique top-camera images | **4,056** |
| Total image-text examples | **12,168** |
| Train | **8,382** |
| Validation | **2,121** |
| Test | **1,665** |

The dataset is designed so that both modalities matter:

- the same broad command appears with different execution-phase images;
- the same exact image can be paired with a compatible or incompatible command.

### Causal multimodal evaluation

A dedicated held-out evaluator tests whether model decisions actually depend on both vision and language.

| Test | Result |
|---|---:|
| Normal held-out test accuracy | **100%** |
| Same command + different phase image, scored against original phase | **0%** |
| Matching-command accuracy | **100%** |
| Blocked-command accuracy | **100%** |
| Same-image paired command-switch accuracy | **100%** |

Interpretation: within the bounded MISE task distribution, changing the execution-phase image changes the model decision, and changing the command while keeping the image fixed also changes the decision correctly.

Run the causal evaluator with:

```bash
python3 scripts/evaluate_vla_planner_causal.py
```

---

## Dependency-Aware Bimanual Execution

The learned VLA output is not allowed to launch arbitrary skills.

A validated dependency graph constrains which skill can legally execute next. The scheduler also enforces arm and object resource constraints, allowing safe parallelism only where explicitly supported.

The full task therefore combines:

```text
learned task-progress estimation
        +
validated dependency constraints
        +
deterministic camera-guided manipulation
```

This keeps the learned component bounded while preserving physically validated execution.

---

## Adaptive Recovery

MISE detects failed or incomplete physical outcomes and can select among predefined validated recovery skills.

The recovery layer considers the current task context, candidate feasibility, prior recovery outcomes, retry budget, and estimated execution cost before selecting a correction.

Typical recovery behavior is:

```text
failure detected
      ↓
filter valid recovery candidates
      ↓
select recovery strategy
      ↓
physical re-grasp / correction
      ↓
camera verification
      ↓
continue task
```

In the final fixed-seed VLA-guided evaluation, recovery was activated in **8 of the 10 successful runs**.

The recovery **selection is adaptive**; the recovery motion primitives themselves are predefined and validated rather than learned trajectory generation.

---

## Physical Verification

Full-task success is not based only on a controller declaring completion.

The system checks physical outcomes including:

- drawer opening
- arm/object contact provenance
- plate placement
- spoon retrieval
- physical A-to-B spoon handoff
- spoon placement
- fork retrieval and placement
- upright mug placement
- placement stability
- forbidden-collision conditions

The controller does not directly teleport free objects to goal poses.

---

## Intel OpenVINO Deployment

The frozen VLA model was exported to OpenVINO and validated for numerical parity before hardware benchmarking.

### OpenVINO parity

| Metric | Result |
|---|---:|
| OpenVINO version | **2026.0.0** |
| Parity samples | **30 held-out samples** |
| PyTorch accuracy | **100%** |
| OpenVINO accuracy | **100%** |
| Prediction parity | **100%** |
| Maximum absolute logit error | **2.86 × 10⁻⁶** |

The model was then executed on a real Intel Core Ultra laptop with:

```text
CPU : Intel(R) Core(TM) Ultra 7 155H
GPU : Intel(R) Arc(TM) Graphics (iGPU)
NPU : Intel(R) AI Boost
```

### Measured Intel hardware results

| Device | Precision | Sample accuracy* | p50 latency | p95 latency | Single-stream throughput |
|---|---:|---:|---:|---:|---:|
| Core Ultra 7 155H CPU | FP32 | **100%** | **7.354 ms** | **11.468 ms** | **124.4 inf/s** |
| Intel Arc iGPU | FP16 | **100%** | **0.964 ms** | **1.314 ms** | **992.7 inf/s** |
| Intel AI Boost NPU | FP16 | **100%** | **2.078 ms** | **2.901 ms** | **474.9 inf/s** |

\*Accuracy in this hardware benchmark refers to the **50 deterministic held-out samples used by the benchmark**, not the complete 1,665-record test split.

The Intel Arc iGPU achieved sub-millisecond median model inference while preserving all sampled predictions.

### Intel evidence

- [Benchmark screenshot](docs/evidence/intel/intel_openvino_benchmark.png)
- [Machine-readable benchmark JSON](docs/evidence/intel/intel_vla_openvino_benchmark.json)
- [`scripts/benchmark_vla_intel.py`](scripts/benchmark_vla_intel.py)
- [`src/mise/learning/vla_openvino_runtime.py`](src/mise/learning/vla_openvino_runtime.py)

---

## Running the Project

### Requirements

Recommended environment:

- Python 3.12
- MuJoCo
- NumPy
- Node.js for the web console
- OpenVINO for deployment experiments
- OSMesa for headless Linux rendering

Initialize the repository:

```bash
git submodule update --init --recursive
make setup
```

Build the web console:

```bash
cd web
npm ci
npm run build
cd ..
```

Start the server on a headless Linux host:

```bash
MUJOCO_GL=osmesa python3 -m mise.cli serve \
  --host 0.0.0.0 \
  --port 8000
```

Then open or forward port `8000`.

---

## Run the Complete Physical Task

From the console, use:

```text
Set the table.
```

Or run the physical controller directly:

```bash
MUJOCO_GL=osmesa python3 -m mise.cli full \
  --seed 1001 \
  --recovery-mode adaptive
```

The run writes its evidence into the configured run directory.

---

## Run the VLA-Guided Evaluation

The VLA-guided evaluator loads the learned progress/skill gate and authorizes execution through the validated task graph:

```bash
MUJOCO_GL=osmesa python3 scripts/evaluate_vla_guided_full_task.py \
  --seed 1001 \
  --device cpu
```

The final fixed-seed suite uses seeds `1001` through `1010`.

The browser console and the VLA-guided evaluator are separate execution entry points; the reported VLA-guided 10/10 result comes from the dedicated evaluator.

---

## VLA Training and Evaluation

Build the VLA dataset:

```bash
python3 scripts/build_vla_planner_dataset.py
```

Train:

```bash
python3 scripts/train_vla_planner.py
```

Run causal evaluation:

```bash
python3 scripts/evaluate_vla_planner_causal.py
```

Export to OpenVINO:

```bash
python3 scripts/export_vla_planner.py
```

Run the Intel hardware benchmark on the Intel target system:

```bash
python scripts/benchmark_vla_intel.py
```

---

## Multi-Camera Evidence

Each recorded full-task run can retain:

```text
top
wrist_a
wrist_b
side_a
side_b
```

The controller uses calibrated task observations for execution, while the additional views provide visual evidence and replay support.

Final submission videos are retained under:

```text
docs/evidence/videos/
```

---

## Repository Highlights

```text
src/mise/
├── full_task.py
├── planner.py
├── scheduler.py
├── supervisor.py
├── recovery_memory.py
└── learning/
    ├── vla_planner.py
    ├── vla_runtime.py
    ├── vla_openvino_runtime.py
    ├── full_task_model.py
    └── full_task_runtime.py

scripts/
├── build_vla_planner_dataset.py
├── train_vla_planner.py
├── evaluate_vla_planner_causal.py
├── evaluate_vla_guided_full_task.py
├── export_vla_planner.py
├── benchmark_vla_intel.py
└── evaluate_full_task_policy.py

docs/
├── images/
│   └── mise_architecture.png
└── evidence/
    ├── intel/
    │   ├── intel_openvino_benchmark.png
    │   └── intel_vla_openvino_benchmark.json
    └── videos/
        ├── top.mp4
        ├── side_a.mp4
        ├── side_b.mp4
        ├── wrist_a.mp4
        └── wrist_b.mp4
```

---

## Scope and Transparency

MISE is intentionally scoped to a bounded table-setting environment.

- The VLA component is a **task-specific progress/skill gate**, not a general-purpose foundation-model VLA.
- The complete low-level table-setting controller is not learned end-to-end.
- The validated dependency graph supplies legal task successors.
- Recovery selection is adaptive, while recovery trajectories are predefined validated skills.
- The physical evaluation is performed in MuJoCo simulation rather than on real SO-101 hardware.
- Intel measurements evaluate the learned VLA inference component, not full MuJoCo simulation throughput.
- The 10-seed evaluation measures performance inside the declared randomization envelope and should not be interpreted as unrestricted generalization.

A full-table ACT controller was also explored during development. Although it achieved low offline validation error, it did not pass closed-loop physical validation and is therefore retained only as an experimental research component rather than presented as the final controller.

---

## Evidence Summary

| Capability | Final evidence |
|---|---|
| Full VLA-guided task | **10/10 fixed seeds** |
| Adaptive recovery | **8/10 successful runs used recovery** |
| Physical inter-arm handoff | **Verified** |
| Parallel two-arm execution | **Drawer + mug** |
| Full VLA test split | **1,665 records** |
| Visual causal intervention | **Decision changes with phase image** |
| Language causal intervention | **100% paired command switching** |
| OpenVINO prediction parity | **Passed** |
| Intel CPU execution | **Verified** |
| Intel Arc iGPU execution | **Verified** |
| Intel AI Boost NPU execution | **Verified** |
| Intel Arc iGPU p50 | **0.964 ms** |
| Multi-camera evidence | **5 synchronized views** |

---

## Project

**MISE — Multi-modal Instruction to Skill Execution**

A bounded Physical AI system combining multimodal task-state estimation, dependency-aware bimanual execution, camera-grounded verification, adaptive recovery, and efficient Intel OpenVINO deployment.
