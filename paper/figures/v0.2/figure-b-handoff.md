# Figure B. Handoff readiness and dwell confirmation

Figure B. Selected handoff mechanisms, frozen proprioceptive readiness, and failed dwell confirmation. (a) Among 50 outcome-selected seed–severity cases spanning 28 unique seeds, 39 never retained after donor release, 8 showed retention without physical certification, and 3 never established dual grasp; these are diagnostic counts, not independent prevalence estimates. (b) Each point is the actual saved receiver-grasp final-ten-sample population SD (radians; recomputed from saved gripper samples). A threshold of 0.003489705660270892 rad was selected using development seeds 3001–3100 and frozen for confirmation seeds 5001–5100. Only reached episodes are shown: 94/100 development and 93/100 confirmation; deterministic horizontal offsets aid visibility only. (c–d) Confirmation yields TP/FP/TN/FN = 56/0/27/10, sensitivity 56/66 = 84.8% (95% Wilson 74.3–91.6%) and specificity 27/27 = 100% (87.5–100%). Physical certification is an offline label, not a policy input. (e) Baseline/always/gated one-second dwell yield 14/17/17 certified handoffs among 20 reached development episodes and 68/72/73 among 93 reached confirmation episodes; marginal intervals are 95% Wilson. (f) Gated versus baseline confirmation rescues 7 and loses 2 cases (both successful 66; neither 18), +5.3763 percentage points, exact two-sided McNemar p=0.1796875. The prespecified positive-effect and p<0.05 criterion was not met. Confirmation full-task success, on all 100 episodes, is 63/70/68 for baseline/always/gated; gated versus baseline p=0.125 is secondary. The dwell is a one-second closed-gripper executed-pose hold, not a regrasp or retuned intervention.

| Readiness block | Reached/total | TP / FP / TN / FN | Sensitivity (95% CI) | Specificity (95% CI) |
| --- | --- | --- | --- | --- |
| development | 94/100 | 58 / 0 / 24 / 12 | 58/70 (82.9%; 72.4–89.9) | 24/24 (100.0%; 86.2–100.0) |
| confirmation | 93/100 | 56 / 0 / 27 / 10 | 56/66 (84.8%; 74.3–91.6) | 27/27 (100.0%; 87.5–100.0) |

| Dwell block | Arm | Certified handoff (95% CI) | Full task (95% CI) | Dwell episodes |
| --- | --- | --- | --- | --- |
| development | baseline | 14/20 (70.0%; 48.1–85.5) | 14/20 (70.0%; 48.1–85.5) | 0 |
| development | always_dwell | 17/20 (85.0%; 64.0–94.8) | 17/20 (85.0%; 64.0–94.8) | 20 |
| development | gated_dwell | 17/20 (85.0%; 64.0–94.8) | 17/20 (85.0%; 64.0–94.8) | 8 |
| confirmation | baseline | 68/93 (73.1%; 63.3–81.1) | 63/100 (63.0%; 53.2–71.8) | 0 |
| confirmation | always_dwell | 72/93 (77.4%; 67.9–84.7) | 70/100 (70.0%; 60.4–78.1) | 93 |
| confirmation | gated_dwell | 73/93 (78.5%; 69.1–85.6) | 68/100 (68.0%; 58.3–76.3) | 33 |

- The 50-case taxonomy is selected diagnostic evidence over 28 unique seeds, not 50 independent random trials.
- Development readiness was used to select the threshold; only the separate 5001–5100 block tests the frozen diagnostic.
- Readiness sensitivity/specificity condition on reaching receiver grasp; 7/100 confirmation episodes did not reach it.
- The confirmation raw readiness JSON retains a stale development_only flag; study role follows the frozen threshold/protocol and saved confirmation summary.
- Zero observed false-secure predictions is not proof of zero risk: specificity Wilson lower bound is 87.5%.
- Dwell confirmation failed its prespecified inferential criterion; a useful diagnostic did not establish an effective intervention.
- Handoff denominators are 20 development and 93 confirmation reached episodes; full-task denominators are all 20 and 100, respectively.
- Dwell seed blocks reuse numeric seeds from older stress studies; they are not globally unused.
- The one-second executed-pose closed-gripper dwell is not a regrasp; no post-dwell threshold test, duration tuning, or production-controller change is inferred.
