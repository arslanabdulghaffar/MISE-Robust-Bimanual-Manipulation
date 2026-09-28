# Experiment 8C: receiver stabilization dwell, development analysis

## Fact: provenance and protocol

- The original result was written on 2026-09-19 and found locally before this continuation. It had not been committed. The analysis below uses that record, not a newly selected set of seeds.
- Research branch and remote `research/main` were both at `88ab32f` before this milestone. `src/mise/full_task.py` is unchanged from the validated baseline (`sha256 cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7`).
- All variants used `eval/research/handoff_gate_dev_20.yaml` (seeds 6001–6020), 2× scene perturbation, the same independent physical evaluator, adaptive recovery, and a 7500-control-step budget.
- The receiver readiness rule remained `std(actual B gripper joint over final 10 original receiver_grasp frames) <= 0.003489705660270892`. It was evaluated before donor release and was not reapplied after dwell. Its values match the prior regrasp study exactly on all 20 seeds.
- `always_dwell` holds both arms at their executed joint targets while continuing B's closed-gripper command for one additional second before the original donor-release sequence. `gated_dwell` does this only when the frozen initial readiness rule says insecure. The controller reads robot joints, command history, and the existing plan. Evaluator contact/object state is used only for scoring. No variant directly writes object state.
- A syntax check and one-seed sanity replay passed. A subsequent full 20-seed replay wrote to `/tmp`, leaving the original record intact. All 60 replayed episodes matched the original on handoff, task success, failure reason, completed steps, recovery attempts, intervention count, and direct-object-write audit. Timing measurements are descriptive and were not compared for exact replay equality.

Source result: `artifacts/research/handoff_stability_dwell_dev_20.json` (`sha256 feb168bb61a462a6065128151ea3aa27e8165d275aaee834f1c30648de219c01`). Reproducible analysis: `scripts/analyze_handoff_stability_dwell.py` and `artifacts/research/handoff_stability_dwell_dev_20_analysis.json`.

## Fact: matched results

| Variant | Certified handoffs, conditional on reaching handoff | Full-task successes | Dwell interventions | Wilson 95% for handoff rate |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 14/20 | 14/20 | 0 | 48.1–85.5% |
| Always dwell | 17/20 | 17/20 | 20 | 64.0–94.8% |
| Gated dwell | 17/20 | 17/20 | 8 | 64.0–94.8% |

All 20 seeds reached the handoff step in every variant. Each dwell variant rescued exactly seeds **6004, 6006, 6020** relative to baseline and lost no baseline certified handoff or full-task success. The paired handoff difference was +3/20, or +15 percentage points; the exact two-sided McNemar p-value is **0.25** for either comparison against baseline. The two dwell variants had identical success and failure outcomes on these seeds. All 12 gated episodes that skipped dwell matched baseline in both outcome and total simulated time.

The gate called eight original grasps insecure. All eight received dwell; three were rescued, five did not change their outcome. Always dwell inserted 20 seconds of nominal intervention time across the 20 episodes; gated dwell inserted eight seconds. Total episode time can differ much more because later recovery or failure paths diverge. Mean total simulated episode time was 134.45 s for baseline, 135.53 s for always dwell, and 133.52 s for gated dwell. Those means are **not** estimates of dwell latency savings. Sequential wall times were also descriptive only (11.28, 11.17, and 11.08 s per episode respectively).

Downstream failures remain. Baseline had three `physical_handoff` failures, one joint `placement:fork, physical_handoff` failure, one spoon RGB visibility failure, and one unreachable grasp pose. Each dwell variant had one `physical_handoff` failure, one spoon RGB visibility failure, and one unreachable grasp pose. A changed failure reason can reflect a different later trajectory; it should not be interpreted as a fix to the other components.

## Inference and decision

The prespecified development rule was met: at least one failed baseline handoff was rescued without losing an existing baseline handoff success. A one-second closed-gripper stabilization dwell therefore **deserves fresh confirmatory evaluation**. The 20-seed result does not establish a statistically reliable benefit, and it does not show that readiness gating is more successful than always dwelling. The gating policy achieved the same development outcomes with 12 fewer interventions; that efficiency is a development observation, not a confirmed deployment claim.

No dwell duration, readiness threshold, recovery policy, evaluator threshold, or seed set was tuned after viewing these results. No fresh confirmatory seeds were generated or run in this milestone. Before any confirmation, freeze the exact candidate and analysis protocol in Git, choose one primary variant comparison, and register the new seed list without inspecting outcomes.

## Proposed next journal studies

1. Audit VLA data provenance and rerun training over several random seeds. The generator assigns whole episodes to splits before deriving frames, which prevents direct trajectory/frame split leakage. Its source corpus is only 20 training, five validation, and five test trajectories; repeated model seeds, paired causal modality tests, and independently seeded closed-loop VLA runs are needed before making a robust learned-gate claim.
2. Run controlled component ablations for gate, DAG validation, verification, and recovery where disabling a component still yields a meaningful executable baseline. Preserve the previously failed closed-loop full-task ACT result and assess a stronger learned motor-policy comparator under the same independent evaluator.
3. Expand beyond the single table-setting task and narrow primitive-object perturbation envelope, then profile parallel versus sequential execution and end-to-end latency. Keep the measured Intel CPU/Arc/NPU VLA benchmark claim tied to its 50 deterministic samples per device. Real SO-101 validation would strengthen external validity if hardware becomes available.

The three largest current reviewer risks are: one main simulated task, a learned task-specific progress gate paired with deterministic low-level motor skills rather than a learned motor controller, and limited evidence that the VLA result survives retraining and broader test distributions.
