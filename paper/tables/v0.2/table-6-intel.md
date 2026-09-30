# Table 6. Historical Intel/OpenVINO component deployment (optional)

| Requested device | Device name | Execution device | Precision hint | Compile (s) | Warmup / timed calls | Mean (ms) | p50 (ms) | p95 (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CPU | Intel(R) Core(TM) Ultra 7 155H | CPU | FP32 | 0.261 | 30 / 300 | 8.037793 | 7.354000 | 11.468480 |
| GPU | Intel(R) Arc(TM) Graphics (iGPU) | GPU.0 | FP16 | 8.457 | 30 / 300 | 1.006630 | 0.963650 | 1.314270 |
| NPU | Intel(R) AI Boost | NPU | FP16 | 1.143 | 30 / 300 | 2.103380 | 2.078500 | 2.900525 |

Platform: Windows-11-10.0.26200-SP0; OpenVINO 2026.0.0-20965-c6d6a13a886-releases/2026/0. The same preprocessed first sample was used for 300 timed compiled-model calls after 30 warmups on each device. Image acquisition, resizing, normalization, tokenization, physics and robot control are excluded. Compile time is separate from prediction latency. Precision entries are runtime hints, not an operator-level precision audit.

These measurements belong to the legacy vla_planner_v1 classifier, whose training objective used global label counts, not the corrected five-checkpoint research family. Accuracy and reciprocal-FPS columns are deliberately omitted. This is historical component execution on one machine, not real-robot validation, clean held-out accuracy, independent deployment trials, or end-to-end task throughput. Do not directly compare these prepared-input calls with the preprocessing-inclusive CUDA gate latency in Figure E.
