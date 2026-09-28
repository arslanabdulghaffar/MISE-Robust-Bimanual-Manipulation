# Experiment 8C: receiver stabilization dwell, fresh confirmation

## FACT: frozen design and provenance

The confirmatory seed block (7001–7100) and analysis protocol were committed and pushed in `50f9cec` before the run began. The research-only runner was committed in `1a6b54b`; the analysis code in `dea1c89`. The episode evaluator was the unchanged development implementation (`scripts/research_handoff_stability_dwell.py`, SHA-256 `7a9579e7bb0d81ffc73fbfa2939ccb078d04b717d58cb6286dd2906a0050c8a7`). The frozen protocol is `eval/research/handoff_dwell_confirm_protocol.yaml` (SHA-256 `9adc51941f81c6e8ba567f59e0b5d476218f7221777829d0dff3e8dd5fa7917e`).

All three variants used the same 100 seeds, 2.0× perturbation severity, 7500-step budget, adaptive recovery, and independent physical evaluator. The intervention was a fixed 1.0-second closed-gripper hold after the original receiver grasp and before donor release. `always_dwell` inserted it whenever the original grasp occurred; `gated_dwell` inserted it only when the frozen 10-frame gripper-joint standard deviation exceeded `0.003489705660270892`. There was no regrasp, Cartesian repositioning, second readiness test, privileged policy input, evaluator threshold change, or production `FullTaskController` change.

The sequential run completed all 300 episodes on 2026-09-28. The complete source result is `artifacts/research/handoff_dwell_confirm_100.json` (SHA-256 `9346a62a07225a5a3691de937f1e3547207d202ffef70e7f1d2ff193b971fe97`); the reproducible paired analysis is `artifacts/research/handoff_dwell_confirm_100_analysis.json`. All variants reached handoff on the **same 93 seeds**; the other seven seeds were retained in each 100-seed full-task analysis. No seed was silently excluded from the matched handoff population, and there were no reach-status mismatches.

## FACT: confirmatory outcomes

| Variant | Certified handoffs among 93 reached | Wilson 95% CI | Full-task successes / 100 | Wilson 95% CI | Dwell interventions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 68/93 (73.12%) | 63.32–81.08% | 63/100 (63%) | 53.22–71.82% | 0 |
| Always dwell | 72/93 (77.42%) | 67.93–84.73% | 70/100 (70%) | 60.42–78.11% | 93 |
| Gated dwell | 73/93 (78.49%) | 69.10–85.62% | 68/100 (68%) | 58.34–76.33% | 33 |

The **preregistered primary comparison**, baseline versus gated dwell, was +5/93 certified handoffs, or **+5.38 percentage points**. Its matched table was 66 both certified, two baseline-only (seeds 7007, 7038), seven gated-only (7002, 7006, 7013, 7014, 7019, 7065, 7097), and 18 neither certified. Exact two-sided McNemar **p = 0.1796875**. The prespecified positive-effect/p < 0.05 rule **was not met**. The effect estimate is reported despite the nonsignificant test.

For the prespecified secondary baseline-versus-always-dwell handoff comparison, the matched table was 65 both certified, three baseline-only, seven always-only, and 18 neither: +4/93, or +4.30 percentage points; exact two-sided McNemar p = 0.34375. Gated versus always dwell had 72 both certified, one gated-only (seed 7029), zero always-only, and 20 neither; exact two-sided McNemar p = 1.0. These secondary tests are exploratory, not additional unadjusted superiority claims.

Across **all 100 matched seeds**, baseline versus gated full-task success was 62 both, one baseline-only, six gated-only, and 31 neither: +5 percentage points, exact two-sided McNemar p = 0.125. Baseline versus always was 61 both, two baseline-only, nine always-only, and 28 neither: +7 points, p = 0.0654296875. Gated versus always was 67 both, one gated-only, three always-only, and 29 neither: +2 points in favor of always, p = 0.625. Per-seed transitions for all comparisons are preserved in the structured analysis artifact.

Gated dwell intervened in 33 of the 93 reached-handoff episodes versus 93 of 93 for always dwell, avoiding 60 nominal one-second holds (64.5% fewer interventions). All 67 gated episodes without a dwell, including the seven that never reached handoff, matched their baseline episode on reach status, handoff certification, full-task success, failure, recovery attempts, and simulated episode duration. The nominal inserted simulation time was 33 seconds total for gated and 93 seconds for always. Mean **total** simulated episode times were 124.06 s baseline, 125.95 s always, and 123.695 s gated; paired mean deltas versus baseline were +1.89 s always and -0.365 s gated. Trajectory changes and recovery confound any interpretation of those total-duration deltas as dwell latency. Mean wall times were 10.6331, 10.6334, and 10.4290 s respectively; paired mean wall-time deltas were +0.0003 s always and -0.2042 s gated, descriptive only for this sequential run.

Recovery attempts totaled 78 baseline, 91 always, and 79 gated. The direct-object-write audit found **zero** seeds in every variant. The full failure-string taxonomy is in the structured analysis. Failure strings explicitly containing `physical_handoff` appeared in 13 baseline episodes (one combined with `placement:fork`), six always-dwell episodes, and five gated-dwell episodes. Nine episodes in every arm ended with insufficient spoon RGB visibility, and several seeds failed before handoff on unreachable grasp poses. Failure-string counts do not substitute for the independent handoff-certification endpoint.

## INFERENCE and decision

The fresh block shows a positive handoff point estimate for the one-second gated hold, but the preregistered primary test **does not confirm an improvement**. The development-block +15-point effect did not reproduce at that magnitude; the confirmatory point estimate was +5.38 points and included two lost baseline certifications. This is neither proof of no benefit nor evidence for a statistically reliable benefit. The two dwell policies had similar observed handoff rates, while gating inserted 60 fewer holds; no equivalence or noninferiority margin was registered, so similar observed rates do **not** establish that gating preserves always-dwell efficacy.

The fixed 8C confirmation is complete. Per protocol, stop handoff-timing optimization on these seeds; do not tune the dwell duration or readiness threshold to chase this result. No clear implementation bug was found by the run, checkpoint validation, or direct-write audit.

## PROPOSED next phase (not started)

Prioritize VLA reproducibility: audit trajectory-level splits, frame leakage, training and checkpoint selection, then repeat training across independent seeds on the existing fixed trajectory split and assess held-out and causal-modality tests. The current 20/5/5 train/validation/test trajectory counts—not frame counts—govern independence claims. This note does not claim that VLA training or closed-loop evaluation has begun.
