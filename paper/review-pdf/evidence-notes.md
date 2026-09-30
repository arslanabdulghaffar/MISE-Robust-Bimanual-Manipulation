# Dossier evidence notes — frozen e4a7a13

Read-only verification for Phase 10. All 34 source files in [evidence-notes.json](evidence-notes.json) match Git `e4a7a13647c6d987419fcd3c794bcbcaa633c91b` byte-for-byte. The JSON records exact selectors, SHA-256 hashes, units, extraction scope and pitfalls for 18 fact groups. No simulation, model import, checkpoint load, inference, training, new AUC computation, or prior-artifact modification was performed.

## Values requiring careful wording

- **Requested development AUC ≈0.8446 is unverified.** No readiness AUC source was located in the retained frozen JSON/Markdown/YAML/Python/text records. The two incidental `0.8446` Git-search matches belong to an unrelated OOD macro-F1 value. The raw development feature/label records, threshold YAML, confirmation summary and collector were inspected, but none supplies a saved AUC. Do not substitute balanced accuracy or calculate a new AUC in this frozen-results phase. Author question: supply the historical source if this value is to be shown. JSON F09 records the search scope.
- “Different-phase-image accuracy = 0” means agreement with the **original** image's phase label after replacement, not correctness for the replacement image's phase.
- “100% Intel accuracy” describes 50 deterministic samples per device from the contaminated **legacy prototype**, not all 1,665 test records, corrected checkpoints, or clean generalization.
- The DAG has only four prerequisite edges: 1→3, 3→4, 4→5, 1→6. The registered schedule `(1 ∥ 7), 2, 3, 4, 5, 6` is not a chain of additional prerequisites. Node 7 is arm-B mug placement.

## Architecture and classifier evidence

**F01.** Exact trainable-parameter count is **11,415,623**, retained identically in all five [training-provenance records](../../artifacts/research/vla_five_seed_reproducibility.json). Source inspection of [vla_planner.py](../../src/mise/learning/vla_planner.py) gives RGB 128×128; ResNet-18 features 512→256; token embeddings 96; masked mean pooling and 96→96 text projection; concatenation 352→256→7 logits. The vocabulary contains 53 entries including PAD/UNK; maximum length is 24 tokens. Fusion dropout is 0.1. This is a task-specific classifier, not a general-purpose VLM.

**F02–F04.** [Original split audit](../../artifacts/research/vla_split_audit.json):

| Split | Represented / planned trajectories | Images | Frame–command records |
| --- | ---: | ---: | ---: |
| Train | 20 / 20 | 2,794 | 8,382 |
| Validation | 5 / 5 | 707 | 2,121 |
| Test | 4 / 5 | 555 | 1,665 |

Failed test source 62001 contributes no classifier examples. All cross-split trajectory/seed, image-path, image-SHA256 and image–command pair intersections are empty. Exact isolation does not exclude near-duplicate visual structure. Three commands per image and frames within trajectories are dependent. Train-only counts for classes 0–6 are `[2794, 880, 760, 1120, 600, 1068, 1160]`; the historical global-count objective included held-out labels.

**F05.** [Five-seed aggregate](../../artifacts/research/vla_five_seed_reproducibility.json): seeds 42/123/2026/3407/7777 select epochs 2/3/2/2/2. Each best validation macro recall and fixed-test accuracy/macro recall/macro F1 is 1.0. Each different-phase image score is 0.0 on 555 original-label pairs; matching, incompatible-WAIT and both-correct language scores are 1.0 on 555 image pairs. Shared four-trajectory test results establish bounded retraining stability, not broad generalization.

**F06.** [Fresh audit](../../artifacts/research/vla_fresh_holdout_audit.json): 25 sources attempted, 24 successful/represented, 3,360 images and 10,080 records. Failed source 8024 was not replaced. Saved exact overlap checks against all original splits are empty. Collection remains success-conditioned and within the same task distribution.

## Readiness, recovery and negative results

**F07–F08.** The [frozen threshold](../../eval/research/handoff_readiness_threshold.yaml) is 0.003489705660270892 rad, secure at or below the final-10-sample population SD of actual receiver gripper position. Development: 94/100 reached, TP/FP/TN/FN = 58/0/24/12. [Confirmation](../../artifacts/research/handoff_readiness_confirm_summary.json): 93/100 reached, 56/0/27/10; sensitivity 56/66 = 84.848%, Wilson 95% 74.307–91.556%; specificity 27/27 = 100%, Wilson 87.544–100%. The point criteria pass; the specificity lower confidence limit does not exceed 90%.

**F10.** [Regrasp development](../../artifacts/research/handoff_gate_dev_20.json), matched seeds 6001–6020 at 2×: all 20 reach handoff. Baseline succeeds in 14/20, always-regrasp in 0/20, gated-regrasp in 12/20. Always intervenes 20 times; gated intervenes/stops eight times. No failed baseline outcome is rescued. This is a negative development result, not a universal prohibition on regrasp.

**F11.** [Fork orientation/timeout study](../../artifacts/research/fork_recovery_dev_10.json): `current_55`, `current_75`, `alternate_55`, `dual_75` share seeds 4001–4010. All four achieve 3/10 at 3× and 1/10 at 4×, with identical per-seed success maps. Eighty condition episodes are not 80 independent seeds; no improvement is not equivalence.

**F14.** [Selected handoff traces](../../artifacts/research/handoff_trace.json): 50 seed×severity cases from 28 unique seeds; 39 never retain after donor release, eight retain but are uncertified, three never establish dual grasp. The observed 47/50 both-hold cases give the requested 94% **within this selected failure set**, not across all handoffs.

**F15.** [Dwell development](../../artifacts/research/handoff_stability_dwell_dev_20_analysis.json) has baseline 14/20 versus always/gated 17/20, exploratory p=0.25. [Confirmation](../../artifacts/research/handoff_dwell_confirm_100_analysis.json) gives conditional handoff 68/93, 72/93, 73/93; primary baseline→gated p=0.1796875 fails the frozen criterion. Seven rescues and two losses coexist. Full-task 63/100, 70/100, 68/100 is a separate endpoint. Fewer holds do not establish equivalent efficacy or faster completed tasks.

**F16–F17.** [Visibility-only fallback](../../artifacts/research/perception_visibility_ceiling_100.json) retains 91/62/31/12 successes per 100, with fallback episodes 0/4/26/41 and calls 0/4/37/60. It is not a general perception oracle. [Strong contrast](../../artifacts/research/vla_closed_loop_contrast_analysis.json) is one checkpoint on 30 matched environments: 30 pre-handoff gate stops but 29 additional failures versus clean. A lagging estimate is not a temporal prediction reversal.

## Ancillary ACT and Intel evidence

**F12.** Saved ACT validation minima are 0.010068129997836954 rad at step 8000 for [V1](../../artifacts/models/full_task_act_v1/training_metrics.jsonl), and 0.009804490870970305 rad at step 7250 for [V2](../../artifacts/models/full_task_act_v2/training_metrics.jsonl), each with 7,050 observations. Both [V1](../../artifacts/eval/full_task_smoke_63000.json) and [V2](../../artifacts/eval/full_task_v2_smoke_63000.json) fail full-task success on the same seed 63000 despite `controller_done=true`; each records 4,131 actions. The saved smokes do not bind evaluated checkpoint bytes to those minima. Separate nominal mug-only learning achieved 10/10; do not claim all learned control failed.

**F13.** [Intel benchmark](../../docs/evidence/intel/intel_vla_openvino_benchmark.json), milliseconds:

| Device | p50 | p95 |
| --- | ---: | ---: |
| Core Ultra 7 155H CPU | 7.354000001214445 | 11.468480119947344 |
| Arc iGPU | 0.9636500617489219 | 1.3142701005563142 |
| AI Boost NPU | 2.078499994240701 | 2.9005248332396154 |

Each device scores 50/50 deterministically spaced records. Timings use 30 warmups and 300 calls on the same first prepared sample, excluding acquisition/preprocessing/compilation. Float32/float16/float16 are precision hints. [Export provenance](../../artifacts/models/vla_planner_v1/openvino/model_manifest.json) binds the legacy IR, not corrected five-model checkpoints; separate 30-sample local export parity has maximum logit error 2.86102294921875×10⁻⁶. No end-to-end latency or real-robot claim follows.

The JSON's `negative_results_page` maps all six requested negative findings to their fact records. Its `author_questions` retains the unsupported-AUC question rather than filling the gap.
