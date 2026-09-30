# Readiness and dwell: provenance reconciliation

Revision-planning audit at frozen research HEAD `197c9683b9524186e460f618b81f9af82d739288`. This document reads existing source, protocols, Git history and saved rows only. No experiment, simulation, model inference, training, old analysis runner, or artifact rewrite was performed. Study IDs below also appear in the [master experiment index](master-experiment-index.md).

## Finding

**READY-CONF and DWELL-CONF are different populations and different questions.** READY-CONF uses seeds **5001–5100**; DWELL-CONF uses **7001–7100**. The equal reached count of 93 is coincidental, not a shared set of episodes. The former evaluates a frozen predictor without intervening; the latter compares three physical intervention policies on matched seeds within its own block.

Consequently, **66/93 versus 68/93 certification** and **37 predicted-insecure cases versus 33 gated holds** are not discrepancies to “correct.” The raw counts, populations, source versions and endpoint distinctions must remain visible.

| Study / condition | All environment seeds | Reached denominator | Independently certified handoffs | Predicted insecure before intervention | Executed holds | Full-task successes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| READY-DEV, threshold development | 3001–3100 | 94 | 70 | 36 | 0; diagnostic only | 62/100 |
| READY-CONF, frozen threshold | 5001–5100 | 93 | 66 | 37 | 0; diagnostic only | 61/100 |
| DWELL-CONF, baseline | 7001–7100 | 93 | 68 | **Not logged** | 0 | 63/100 |
| DWELL-CONF, always dwell | 7001–7100 | 93 | 72 | 33 | 93 | 70/100 |
| DWELL-CONF, gated dwell | 7001–7100 | 93 | 73 | 33 | 33 | 68/100 |

The dwell baseline contains `initial_readiness: null` for all 100 rows. The 33 insecure decisions are directly recorded in both intervention arms; do not mislabel this as an independently measured baseline confusion matrix.

## Exact definitions and checks

The feature is the population standard deviation (`np.std`, `ddof=0`) of actual receiver/B gripper joint position over the last ten samples of the original `receiver_grasp` segment. Units are radians. The frozen rule is secure when

\[
\sigma_B\leq 0.003489705660270892.
\]

Use approximately **0.00349 rad** in prose and retain the exact value in the [threshold configuration](../../eval/research/handoff_readiness_threshold.yaml). The threshold was selected by maximizing balanced accuracy on READY-DEV. It was not retuned on either confirmation block. The saved READY-CONF last-ten windows span approximately **0.300 simulated seconds from first to last sample**; adjacent samples alternate approximately 0.032/0.034 s under the 30 Hz control schedule. Ten samples are not ten independent observations. A population-standard-deviation recomputation from saved joint samples agrees with every stored confirmation feature to a maximum absolute difference of `1.734723475976807e-18` rad.

For READY-CONF, a positive offline label is **eventual independent physical handoff certification**, not “physical security directly observed at this instant.” Simulator contact/retention state supplies offline labels only. The full independent evaluator requires the transfer history, including A-only grasp, dual grasp, then B-only retention for the configured duration; symbolic completion or final spoon placement does not substitute for that label.

From [raw readiness confirmation](../../artifacts/research/handoff_readiness_confirm_100.json), selectors `results[].reached_handoff`, `results[].handoff_complete`, and `results[].phase_features.receiver_grasp.end_actual_std` independently reproduce:

- TP 56, FP 0, TN 27, FN 10; positives `56 + 10 = 66`, negatives `0 + 27 = 27`.
- Predicted secure `56 + 0 = 56`; predicted insecure `27 + 10 = 37`; total 93.
- Sensitivity `56/66 = 84.8485%`, Wilson 95% **74.307–91.556%**; specificity `27/27 = 100%`, Wilson **87.544–100%**. These match the [saved summary](../../artifacts/research/handoff_readiness_confirm_summary.json).
- The frozen point-estimate requirements (specificity at least 90%, sensitivity at least 60%) pass. The lower specificity confidence bound is below 90%; zero false-secure observations among 27 negatives is not proof of zero risk.

From [raw dwell confirmation](../../artifacts/research/handoff_dwell_confirm_100.json), selectors `variants.*.results[].{seed,reached_handoff,handoff_complete,initial_readiness,handoff_dwell_count,full_task_success}`:

- Each variant contains exactly the 100 ordered seeds 7001–7100. All three have the same 93 reached seeds and the same seven unreached seeds: **7021, 7058, 7059, 7064, 7067, 7069, 7071**.
- Every reached always/gated episode has exactly one initial-readiness object. Those complete objects are identical between the two arms for every paired seed; both contain 33 insecure and 60 secure predictions. There are zero disagreements between `std <= threshold` and stored `secure`.
- Gated hold occurrence equals `initial_readiness exists AND NOT secure` for every row: **zero rule mismatches**. Always inserts 93 holds; gated inserts 33. Unreached episodes receive no hold.
- The 33 gated-intervention seeds are **7001, 7002, 7004, 7005, 7006, 7007, 7012, 7013, 7014, 7016, 7019, 7024, 7032, 7033, 7037, 7038, 7039, 7040, 7046, 7050, 7057, 7063, 7065, 7066, 7080, 7084, 7086, 7091, 7093, 7094, 7096, 7097, 7099**.
- The baseline-versus-gated primary handoff table is **66 both certified / 2 baseline only / 7 gated only / 18 neither**, giving +5/93 and exact two-sided McNemar **p = 0.1796875**. The preregistered improvement criterion fails. Here “66 both” is an intersection within DWELL-CONF; it is not READY-CONF's 66 positives.
- All 100 seeds remain in the secondary full-task denominator. The lower hold count is not an equivalence/noninferiority or faster-completion result.

The collector definitions of *reached* are not textually identical. [Readiness collection](../../scripts/research_handoff_proprioception.py) uses any stored `receiver_grasp` sample; [dwell evaluation](../../scripts/research_handoff_stability_dwell.py) marks entry into an active handoff step. In these saved dwell intervention arms, all 93 reached rows also have the initial readiness measurement, so no reached-without-measurement discrepancy occurs. Do not assume these predicates are interchangeable for arbitrary future failures.

## Code identity, protocol freeze and archive chronology

An artifact's Git introduction commit is an **archive event**, not necessarily the code revision used when it ran. A compatible retained source blob is likewise not proof of an exact repository-wide runtime HEAD. Git chronology supports the freezes below; external push timing is documented in the original research notes, not independently reconstructed from an external service here.

| Item | Exact retained identity / date (UTC) | What it establishes |
| --- | --- | --- |
| Shared production controller source | `src/mise/full_task.py`, SHA-256 `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7`; last source-change commit `1edc841aafc74309c9201e88f2e84a1ee4815aa6`, 2026-09-16 12:38:48 | Compatible unchanged production source across these journal studies; not a raw readiness run-HEAD field |
| Readiness collector | `scripts/research_handoff_proprioception.py`, SHA-256 `9571b2c5b865d494563e0ebf24d54b37b84358a90aee3e05afe1c1d9614bdd3b`; commit `821d4bb25b6e365a46a03cae6f6685a6d8030670`, 2026-09-19 14:06:32 | Recorded measurement/label implementation available before confirmation |
| Readiness freeze | `45b8bafb339cde04a13954de37188c4ea9c26e56`, 2026-09-19 14:15:52 | Threshold and 5001–5100 seed file committed before saved confirmation creation time 14:36:28 |
| Readiness outcome archive | `1717d0c5a5b5451d84741870fe387ae768b6ba68`, 2026-09-19 17:43:14 | Raw confirmation and summary preservation; **not** asserted to be run HEAD |
| Dwell episode implementation | `scripts/research_handoff_stability_dwell.py`, SHA-256 `7a9579e7bb0d81ffc73fbfa2939ccb078d04b717d58cb6286dd2906a0050c8a7`; `eaeb9893492d90e0677513c6d125dc1498078e10`, 2026-09-28 07:50:42 | Frozen research subclass adds a hold without modifying production controller; exact hash is embedded in confirmation raw result |
| Dwell protocol freeze | `50f9cecd4b1668268577927919721d00a547bd10`, 2026-09-28 08:02:40 | Population, intervention, endpoints and analysis fixed before saved run creation |
| Dwell orchestration runner | `1a6b54bb091745312c65e66aa00de18d6e339f31`, 2026-09-28 08:04:01 | Runner checks frozen episode-source and protocol hashes; source available before run creation 08:04:21 |
| Dwell analysis implementation | `dea1c8950e77e288c6f846d49bc9857bb6cada0d`, 2026-09-28 08:09:19 | Analysis code committed while the run was in progress, implementing already frozen rules |
| Dwell outcome archive | `e37f0c9cead54b2a935b010b0fe6d92d63c0697d`, 2026-09-28 08:59:23 | Result/analysis preserved after saved completion 08:57:36; not a claim that this was runtime HEAD |

The raw READY-CONF file does **not** embed repository run HEAD or a complete executed-dependency fingerprint. The dwell raw file binds the episode implementation and protocol hashes but likewise does not record exact whole-repository runtime HEAD. Report those limits instead of substituting an outcome archive commit.

Relevant exact configuration hashes:

| Configuration | SHA-256 |
| --- | --- |
| `eval/research/handoff_readiness_threshold.yaml` | `b7a4b2fb1dfbf5e99111513360a2032650285f12809e9d2098d2f4d93bc65e50` |
| `eval/research/handoff_readiness_confirm_100.yaml` | `b8c8d4d5044711c77ede5bb8f938f347c8b85b5b464a5f7289109eac1fbfa3c2` |
| `eval/research/handoff_dwell_confirm_protocol.yaml` | `9adc51941f81c6e8ba567f59e0b5d476218f7221777829d0dff3e8dd5fa7917e` |

DWELL-CONF fixes severity 2×, 7,500 control steps, adaptive registered recovery, one 1.0-second closed-gripper hold at executed poses, no Cartesian repositioning/regrasp, no threshold retuning and no second readiness test. The hold is inserted before donor release using only proprioception and command history; privileged certification remains offline scoring.

## Genuine anomalies and remaining limitations

1. **READY-CONF metadata inconsistency:** the raw file retains `development_only: true` and the development collector schema. This conflicts with the intended confirmation role established by the pre-outcome frozen config/seeds and saved confirmation summary. Preserve the original bytes and disclose the inconsistency. No within-study confusion-count inconsistency was found.
2. **Different reach predicates:** explicitly noted above. A future protocol must define the conditioning event precisely rather than inheriting a shared field name.
3. **No baseline readiness measurement in DWELL-CONF:** do not fabricate a baseline confusion matrix or identify 33 directly measured baseline-insecure cases. Intervention-arm initial measurements are paired and identical before their different hold policies act.
4. **“Fresh” is qualified:** the readiness block is disjoint from the inspected development records. Dwell 7001–7100 is disjoint from readiness and intervention-development blocks, but 7001–7010 occur in an earlier different-controller family-stress study. Likewise 6001–6002 recur in an older pilot. The [earlier provenance audit](paper-recovery-evidence-audit.md#cross-study-seed-reuse-qualify-fresh) documents this; no claim of globally unused seed numbers is justified.
5. **Requested AUC is unverified:** no frozen AUC record was located in the earlier source audit. Do not manufacture a ROC/AUC or import an unrelated numerical occurrence into this reconciliation. New statistical additions require the separate revision plan.

## Manuscript-ready correction

> The frozen proprioceptive readiness rule was evaluated without intervention on 100 seeds (5001–5100), of which 93 reached receiver grasp: 66 subsequently certified handoffs and 37 predicted-insecure cases. A separate matched intervention study used 100 different seeds (7001–7100), again with 93 reached cases. Its baseline certified 68 handoffs, and the intervention arms recorded 33 initially insecure cases; gated dwell therefore inserted 33 holds. These are distinct populations, so the certification and intervention counts are not expected to equal the readiness-confirmation counts. The gated intervention's positive handoff point estimate did not pass the preregistered efficacy criterion.

Existing wall times are planning context only: READY-DEV sums to **1,146.021612 s**, READY-CONF **1,134.680403 s**, and DWELL-CONF baseline/always/gated sum to **1,063.312723 / 1,063.339334 / 1,042.896963 s**, respectively. Different collection/logging paths and later failures affect timing; these are not calibrated speed comparisons or new runtime experiments.
