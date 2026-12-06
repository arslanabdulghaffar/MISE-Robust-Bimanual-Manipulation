# MISE post hoc statistical sensitivity analysis

**POST HOC SENSITIVITY ANALYSIS.** The completed D4 and D2 confirmation records support two directional statements under the independent-source simulator model. P3 had lower completion than the implemented P2 under mild disturbance. The augmented fixed panel had higher strong-contrast completion in the D2 confirmation. Both directions remain when the four primary comparisons share one family, with the D2 lower endpoint only +0.7597 pp. The frozen results and manuscript are preserved.

## Inputs, endpoint, and sampling target

| Input check | D4 | D2 confirmation |
| --- | ---: | ---: |
| Unique source environments | 100 | 20 |
| Assigned, started, and completed cells | 3,600 | 600 |
| Combined task successes across assigned cells | 1,513 | 432 |
| Combined and independent score disagreements | 0 | 0 |
| Distinct logged pairing-state fingerprints | 300 post-disturbance source-condition states | 20 initial source states |
| Frozen seed range | 2053818501–2053818600 | 2053818701–2053818720 |
| Freeze UTC | 2026-11-23 21:21:35 | 2026-11-23 21:26:58 |
| First final start UTC | 2026-11-23 21:21:51 | 2026-11-23 22:08:16 |

**Endpoint reconciliation.** The original analyzed flag is `result.independent_success` in `analyze_d4.py:44` and `analyze_d2_confirmation.py:42`. The sensitivity request specifies the saved combined flag `result.success`. The combined endpoint also requires controller completion and absence of controller or direct-write failure in `scripts/useful_veto_harness.py:179–186`. The flags were compared for every retained branch and are identical in these cohorts. The requested combined score therefore reproduces the frozen point estimates without recoding, dropping, or adding an outcome. The existing D2 early gate stops remain scored noncompletions.

**Verified pairing and selection.** The two frozen source grids and fit panels match every lifecycle record and checkpoint pin. Start and terminal hashes agree with both the earlier handoff raw manifest and the follow-up lifecycle audit. The D4 conditions share a per-source prefix. Within condition, they share the same post-disturbance integration-state hash before the policy branch. D2's two panels, conditions, and fits share the same seed and initial-state hash. P0 and P2 each supply one recorded outcome per source and condition. Reusing that result to form five differences never increments the source count. The frozen panels are V0 fits in D4 and paired original and augmented fits in D2 confirmation, each using 42, 123, 2026, 3407, 7777. The 15 checkpoint hashes, two frozen protocol hashes, assignment grids, audited development exclusions, and freeze-before-start timestamps were checked. The seed blocks are explicit sequential ranges in `freeze_d4.py:17–37` and `confirm_d2.py:172–194`. Full participation of both prelisted cohorts is verified.

**Cross-source isolation.** `src/mise/full_task.py:78–100` constructs a new environment and uses a local NumPy generator seeded by source. `src/mise/sim.py:35–55,70–80` allocates fresh model/data and RNG state. `d4.py:604–624` resets Python and NumPy seed state for each source. The copied D4 branches share the source's own model and renderer and use a recorded RNG restoration within that source. The integration-state prefix hashes are distinct across all 100 D4 sources. `confirm_d2.py:109–121` reseeds and creates a new session for each paired episode. `d4.py:75–87` constructs a fresh controller and evaluator. It disables memory writes and supplies no recovery-memory object, so `src/mise/full_task.py:183–185,229–230` selects an episode-local supervisor. Worker processes are spawned. The only reused policy objects identified are the strictly loaded checkpoints in eval mode with inference mode and fixed token inputs. No cross-source recovery learning, outcome-driven reseeding, or shared mutable controller state was found in the inspected path.

**Target and remaining assumption.** The finite-cohort estimand is the mean paired completion difference across the assigned seeds, conditional on the named fits and conditions. For population inference, the relevant target is expected fixed-panel paired performance over independent draws from this particular synthetic environment generator, with its fixed scene, task, renderer, disturbance or camera condition, controller, and checkpoints. The generator perturbs object positions, mass, and friction within its coded ranges. Separate per-source seeding, fresh per-source environments, outcome-blind selection, and state isolation support an independent-source modeling assumption. The seed lists were fixed, consecutive integers. The records cannot verify literal independent random selection of seed identifiers, probabilistic independence of these deterministic PRNG outputs, or the absence of all unobserved platform coupling. No unconditional design-based population coverage is claimed for the fixed lists. The coverage statements below hold **under the independent-source model**. If that model is declined, retain the exact finite-cohort estimates and use the intervals only as conditional sensitivity calculations. No training-seed or real-robot sampling target is supported.

## Formula and confidence allocation

For one comparison and condition with the five fixed fits (f), define

```text
X_s = (1/5) sum_f [combined_success(candidate,s,f) − combined_success(reference,s,f)]
effect_pp = 100 × mean_s(X_s)
epsilon = sqrt[2 ln(2/alpha) / n]
CI_pp = [100 max(−1,mean_s(X_s)−epsilon), 100 min(+1,mean_s(X_s)+epsilon)]
```

Theoretical support stays at [-1,1] for all comparisons. For a deterministic arm its single same-source score is used for all five terms. The implementation in `code/analyze_sensitivity.py` uses the same formula for constant and nonconstant scores:

```python
mean = float(sum(scores) / len(scores))
e = math.sqrt(2 * math.log(2 / alpha) / len(scores))
return 100*mean, 100*e, 100*max(-1, mean-e), 100*min(1, mean+e)
```

Hoeffding's Theorem 2, equation (2.6), bounds a one-sided mean tail by exp(−2 n² t² / Σ_s (b_s−a_s)²) for independent bounded variables. For [−1,1] support the denominator is 4n. Apply the theorem to X and −X and sum the two tail probabilities. The resulting upper bound is 2 exp(−n t²/2), whose inversion gives the displayed radius. Clipping retains any covered parameter in the theoretical range. For independent variables with differing expectations the theorem bounds their average expectation. Interpreting this as one generator mean also requires the common simulator target described above. This is a conservative finite-sample lower coverage bound under the assumptions. [Hoeffding 1963, original paper, Theorem 2](https://www.cs.rpi.edu/academics/courses/spring06/random/hoefding.pdf) · [Publisher DOI](https://doi.org/10.1080/01621459.1963.10500830)

- Original family structure mirrored post hoc. D4 mild P3−P1 and P3−P2 each use α=.025. D2 strong and defocus each use α=.025 in a separate family. Under the model, Bonferroni gives at least 95% simultaneous coverage within each pair.
- All other selected comparisons are secondary pointwise with α=.05. The two separate family guarantees do not jointly establish 95% coverage over all effects.
- The supplementary four-primary family uses α=.0125 each, giving at least 95% simultaneous coverage under the model. The union bound needs no independence between contrasts or studies.
- The original hybrid rows are displayed with their original nominal confidence allocation and method. The earlier 81.47% synthetic coverage upper bound rules out a general nominal 97.5% guarantee for that hybrid. It says nothing about actual repeated-sampling coverage for these particular MISE cohorts. D1's historical B3 interval remains withheld. No new D1 interval was calculated.

## Original and post hoc intervals

### Separate primary families

| Study | Condition | Comparison | n | Fits | Effect (pp) | Original method and interval (pp) | New α | Post hoc interval (pp) | Direction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D4 | Mild | P3 − P1 | 100 | 5 | 0 | constant-score probability bound [-5.9052, +5.9052] | 0.025 | [-29.6041, +29.6041] | Unresolved |
| D4 | Mild | P3 − P2 | 100 | 5 | -91.0000 | source percentile bootstrap [-96.2000, -84.6000] | 0.025 | [-100.0000, -61.3959] | Negative |
| D2 confirmation | Strong contrast | augmented − original | 20 | 5 | +72.0000 | source percentile bootstrap [+60.0000, +80.0000] | 0.025 | [+5.8031, +100.0000] | Positive |
| D2 confirmation | Defocus | augmented − original | 20 | 5 | 0 | constant-score probability bound [-26.2389, +26.2389] | 0.025 | [-66.1969, +66.1969] | Unresolved |

### Secondary pointwise comparisons

| Study | Condition | Comparison | n | Fits | Effect (pp) | Original method and interval (pp) | New α | Post hoc interval (pp) | Direction |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D4 | Sham | P3 − P1 | 100 | 5 | 0 | constant-score probability bound [-5.2508, +5.2508] | 0.05 | [-27.1620, +27.1620] | Unresolved |
| D4 | Sham | P3 − P2 | 100 | 5 | -0.2000 | source percentile bootstrap [-0.6000, 0] | 0.05 | [-27.3620, +26.9620] | Unresolved |
| D4 | Sham | P3 − P0 | 100 | 5 | -0.2000 | source percentile bootstrap [-0.6000, 0] | 0.05 | [-27.3620, +26.9620] | Unresolved |
| D4 | Mild | P3 − P0 | 100 | 5 | -92.0000 | source percentile bootstrap [-96.4000, -86.8000] | 0.05 | [-100.0000, -64.8380] | Negative |
| D4 | Strong | P3 − P1 | 100 | 5 | 0 | constant-score probability bound [-5.2508, +5.2508] | 0.05 | [-27.1620, +27.1620] | Unresolved |
| D4 | Strong | P3 − P2 | 100 | 5 | -92.6000 | source percentile bootstrap [-97.0000, -86.8000] | 0.05 | [-100.0000, -65.4380] | Negative |
| D4 | Strong | P3 − P0 | 100 | 5 | -94.6000 | source percentile bootstrap [-98.6000, -90.0000] | 0.05 | [-100.0000, -67.4380] | Negative |
| D2 confirmation | Clean | augmented − original | 20 | 5 | 0 | constant-score probability bound [-23.6377, +23.6377] | 0.05 | [-60.7361, +60.7361] | Unresolved |

### Supplementary four-primary family

| Study and condition | Comparison | Effect (pp) | Post hoc interval (pp), α=.0125 | Direction |
| --- | --- | --- | --- | --- |
| D4 · Mild | P3 − P1 | 0 | [-31.8596, +31.8596] | Unresolved |
| D4 · Mild | P3 − P2 | -91.0000 | [-100.0000, -59.1404] | Negative |
| D2 confirmation · Strong contrast | augmented − original | +72.0000 | [+0.7597, +100.0000] | Positive |
| D2 confirmation · Defocus | augmented − original | 0 | [-71.2403, +71.2403] | Unresolved |

## Review and verification

The requested numerical formula checks agree before and after clipping. At α=.025, the unclipped half-width is 29.6041 pp for n=100 and 66.1969 pp for n=20. The independent checker uses integer paired differences and Decimal arithmetic to reconstruct 960 source-by-contrast scores and all 16 intervals from the portable outcome ledger. It verifies the original interval references and the exact fit/seed grid. Seven synthetic checks cover zero, all gains, all losses, mixed scores, duplicate fit records, missing sources, and invalid support. The all-gains and all-losses tests check clipping.

The A–F claim decisions are in `CLAIM_LEDGER_ADDENDUM.csv`. In brief, A and D are exact finite-cohort observations with unresolved population directions. B and C retain their direction under the independent-source model in both family allocations. Equivalence and generalization to arbitrary training seeds or real robots remain unsupported.

The D4 P2/P3 contrast compares whole policies with different observation access. The 929 restored-but-stopped fit cells come from 94 unique sources. Only 16 P3 post-correction images were retained and reproduced by inference replay. The other historical post-correction images are unavailable. D3 remains a projection, while D4 used executed B5 continuation branches. Reduced downstream exposure after an early stop does not establish a safety benefit. The launcher exit-143 cause remains UNKNOWN.

This addresses the interval-coverage concern enough to prepare a bounded manuscript, with original intervals retained as nominal where appropriate, the new analysis labeled post hoc, and any population claims stated under the independent-source model. A reader who declines that model still has the complete finite-cohort effects.

From the extracted package run `python code/check_sensitivity.py --directory .` using Python 3.11 or newer. For a server-side byte audit and reconstruction run `python docs/research/journal_strengthening_statistics_v1/code/analyze_sensitivity.py --root /root/project/mise`. `SOURCE_LEVEL_EFFECTS.csv` contains each source's five paired outcomes and the supplying receipt hashes. `evidence/VERIFIED_CELL_OUTCOMES.csv` is the compact checked ledger. `INPUT_MANIFEST.json` identifies the authoritative source paths and SHA-256 digests. No simulator or model import is needed for either program.
