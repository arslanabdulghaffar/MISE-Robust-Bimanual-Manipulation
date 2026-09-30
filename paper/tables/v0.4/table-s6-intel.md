# Supplementary Table S6. Historical Intel component timing

Prepared-input classifier inference on one recorded Windows machine using CPU, integrated GPU, and NPU. Each device has 30 warmup calls and 300 timed calls; means/quantiles are descriptive milliseconds, not independent deployment trials. This is a legacy-model component-deployment record, not current-model accuracy or real-robot validation.

| Device | Mean (ms) | Median (ms) | 95th percentile (ms) |
| --- | --- | --- | --- |
| CPU | 8.037793 | 7.354000 | 11.468480 |
| GPU | 1.006630 | 0.963650 | 1.314270 |
| NPU | 2.103380 | 2.078500 | 2.900525 |

| Device | Recorded hardware | Execution device | Precision hint |
| --- | --- | --- | --- |
| CPU | Intel(R) Core(TM) Ultra 7 155H | CPU | FP32 |
| GPU | Intel(R) Arc(TM) Graphics (iGPU) | GPU.0 | FP16 |
| NPU | Intel(R) AI Boost | NPU | FP16 |

| Device | Compile time (s) | Performance hint | Warmup / timed calls |
| --- | --- | --- | --- |
| CPU | 0.260692 | LATENCY | 30 / 300 |
| GPU | 8.456947 | PerformanceMode.LATENCY | 30 / 300 |
| NPU | 1.143280 | PerformanceMode.LATENCY | 30 / 300 |

Platform: Windows-11-10.0.26200-SP0. OpenVINO: 2026.0.0-20965-c6d6a13a886-releases/2026/0. Precision hints do not establish every operator's effective precision. Input acquisition, preprocessing, simulation, and motor execution are excluded; these timings are not directly comparable to synchronized CUDA gate timings including preprocessing. The exported model is the historical prototype with globally weighted training labels, not one of the corrected five research checkpoints. No clean held-out accuracy, robot throughput, end-to-end speedup, or across-machine confidence interval is claimed. Full checkpoint/IR identities are retained in the JSON and provenance.

Full precision and source selectors: [table-s6-intel.json](table-s6-intel.json) and [provenance](table-s6-intel.provenance.json). Descriptive republication of frozen records; no new experiments.
