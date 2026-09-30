# Scientific reframing: constrained monitoring, not nominal success improvement

Planning analysis, 2026-09-30. Verified baseline: `197c9683b9524186e460f618b81f9af82d739288`. No experiment, inference, retraining, manuscript edit or result change is authorized by this document. This addresses authoritative reviewer W1, W2 and W7, with scope implications for W5–W6 and W10–W11. The [verbatim review](independent-review-authoritative-items.md) and [item-by-item response](independent-review-revision-plan.md) preserve the actual concerns separately from this analysis.

## Revised question and hypothesis

**Question:** Can the frozen learned progress estimator serve as a useful constrained monitor at actual authorization boundaries, permitting physically valid continuation and rejecting physically invalid continuation, and how do its errors propagate into independently scored outcomes?

**Prospective hypothesis to test, not a result:** On a separately frozen distribution containing independently labeled valid and invalid physical boundary states, the learned gate distinguishes the two better than a schedule-only always-continue control while quantifying its false-veto cost. Report invalid-state rejection, valid-state acceptance, and their boundary-specific trade-off. A claim of practically useful monitoring additionally requires an author-approved false-veto tolerance and intervention-cost interpretation fixed before evaluation. Neither is inferred from the existing success rates. Limited discrimination or a negative result is an admissible outcome; no policy, threshold, checkpoint or intervention may be selected to force a positive conclusion.

This changes the organizing question, not the historical protocols. Do not retroactively call existing clean/contrast experiments a preregistered useful-veto test. See the [design-only protocol A](../../eval/research/useful_veto_protocol_draft.yaml).

W1 also explicitly permits an honestly negative systems-analysis paper. Recommend the monitoring question because A tests the missing capability, not because its result must be positive. If no additional study is approved, the manuscript must instead claim only the existing negative mechanism and establish a transferable evaluation lesson against the closest work; audited integration alone is not sufficient novelty. Neither this plan nor an unsuccessful A result establishes journal publishability.

## What the architecture can and cannot cause

At boundary b, the network produces a phase class p_b. A fixed rule compares it with the already scheduled phase e_b and a schedule-specific completed-ID summary l_b. Acceptance prepares **the same existing active step**, irrespective of which legal class was predicted; rejection records failure and terminates authorization. The network does not select between two motors skills, supply trajectory parameters, reroute the graph, or invoke recovery. Confidence is recorded but not thresholded. Source: [`FullTaskController.advance`](../../src/mise/full_task.py), [`gate_semantics`](../../scripts/vla_closed_loop_support.py), and [`evaluate_episode`](../../scripts/run_vla_closed_loop_50.py).

Let U be an ungated execution under a fixed initialization, simulator evolution and deterministic controller/recovery. Let A_b denote acceptance at a reached boundary on that execution. Assume read-only rendering/inference does not advance physics; motor actions, recovery, timeout rules and independent scoring are otherwise unchanged; rejection is an unsuccessful terminal episode. Then every accepted prefix of the gated execution is the corresponding ungated prefix. If all gates accept, the actions are unchanged; if any rejects, no alternative successful continuation is generated. For the recorded full-task endpoint,

\[
S_G = S_U\prod_{b\in B(U)} A_b,\qquad S_G\leq S_U.
\]

Here B(U) includes only the boundaries actually reached by U; A_b denotes a potential gate decision on that reference path. Decisions beyond a veto are counterfactual, not claimed observed, and no boundary after U itself terminates enters the product. This is a **conditional architectural argument**, not a distribution-free empirical safety theorem. It would not apply unchanged if wall-clock latency affected real-time dynamics, a rejection triggered corrective actions, the executor were modified, or stopping counted as successful task completion. In the frozen simulator runner, inference is synchronous without physics stepping and an aborted controller does not satisfy `success`.

| Possible causal effect | Boundary on interpretation |
| --- | --- |
| Accept or veto the scheduled preparation boundary | Accepted predictions do not choose a new action. The graph and registered schedule supply the successor. |
| Truncate a continuation that should not occur | Potential monitor utility; not established by the existing clean/contrast data. Requires independently labeled invalid states. |
| Unnecessarily stop a valid continuation | Gate-only contrast supplies a specific observed example under one checkpoint. |
| Change recorded duration, executed actions, reached boundaries and full-task success by stopping | Shorter failed episodes are not faster task completion. Repeated gate calls are not independent robot trials. |
| Add inference cost | Does not establish corrected-model edge deployment or closed-loop hardware deadlines. |
| Prevent a controller from continuing after a veto | “Fail closed” means no further authorization, not certified physical safety, a safe holding maneuver, or recovery. Post-stop settling has not been evaluated as a safety endpoint. |

The unchanged gate **cannot rescue an otherwise failed deterministic trajectory**. An outcome-improving effect would need an additional action-changing mechanism and a separately authorized study. Independent evaluation is a scoring path, not such a mechanism. Online camera checks can trigger bounded corrections; those corrections belong to the deterministic controller, not the learned gate.

## What frozen evidence establishes

| Existing study | Defensible inference | Not established |
| --- | --- | --- |
| Clean closed-loop: 50 environments, seven variants, 350 episodes | All variants succeed on the same 47/50; learned variants have zero rejections. The gate was compatible with these executions. | Useful invalid-state detection, improved nominal success, equivalence, or 350 independent environments. |
| Phase-5 gate-only contrast: 30 environments, one frozen model | Clean and moderate conditions succeed on 29/30; strong contrast stops all 30 at the pre-handoff boundary and succeeds on 0/30. On 29 matched environments this removes an otherwise successful continuation. | Beneficial veto of physically invalid states, five-model replication, broad OOD reliability. The input changes, not the physical boundary state. |
| Offline five-model fresh holdout | High record accuracy on 24 represented success-conditioned trajectories under the declared objective. | Physical validity classification, independent frame-level trials, real-world reliability, general language understanding. |
| Historical recovery comparison | 15/100 without recovery versus 96/100 with registered deterministic recovery in the historical matched block. | A learned-gate effect, general recovery efficacy, or causal isolation of the ranking heuristic. |
| Readiness and dwell confirmation | Different cohorts and endpoints explain 66/93 versus 68/93 and 37 versus 33; the dwell primary criterion was not met. | That a diagnostic predictor necessarily produces an effective intervention. |

Sources: [evidence matrix](paper-evidence-matrix.md), [claim ledger](paper-claim-ledger.md), [statistical audit](paper-statistical-audit.md), [experiment index](master-experiment-index.md), and their linked frozen raw/analysis artifacts. Phase-4 failures are shared seeds 9004, 9007 and 9043. The contrast lag at phase4 is prediction2 outside legal set {3,4}; it is not a class0 rejection or necessarily a decrease relative to the preceding prediction. The sequence 1,1,2,2 is stalled progress relative to the schedule.

## Recovery claim repair

Proposed future manuscript wording:

> In the historical matched 100-environment comparison, the system with bounded registered camera-grounded corrections completed 96 tasks, compared with 15 without recovery. This difference concerns availability and use of deterministic recovery; it is not attributable to the learned progress gate. Direct-only and cautious-only variants replace the complete candidate registry and therefore do not isolate candidate ranking.

An additional source-level limitation matters for proposed study C: with no persistent recovery memory, the current nominal “adaptive” selector minimizes fixed `(duration_s + extra_cost) / success_rate` values over feasible, untried candidates. Direct spoon correction precedes cautious correction whenever both are feasible; the fork candidate is alone in its arm-specific set. A fixed list with the same feasibility and tried-candidate filtering duplicates that policy. Calling this a state-aware learned ranking mechanism would be incorrect. See the [reproducibility audit](reproducibility-gap-audit.md) and [recovery-selection design](../../eval/research/recovery_ranking_protocol_draft.yaml). A useful additional experiment would test genuinely different, predeclared full-registry orderings, not manufacture a weak baseline or add an unrequested adaptive algorithm.

This finding does **not** supply W7's requested empirical comparison with the same complete registry. The reviewer names fixed and state-aware ordering as useful controls, rather than mandating one particular state-aware algorithm. Two distinct fixed orders could test order sensitivity with the registry held constant, but would not establish adaptive-ranking value; a genuinely state-aware policy with justified inputs and frozen parameters is currently missing. Retain W7 as partially addressed/deferred until a suitable comparison is completed, or explicitly withdraw ranking-superiority/adaptivity claims and request acceptance of the narrower paper scope. The saved 96/100 versus 93/100 comparison has exact paired p=0.25 and does not establish superiority over cautious-only; do not retain a favorable unqualified ranking claim.

## Implications for a future manuscript revision

- **Title:** the frozen title remains unchanged. A candidate for author review is “MISE: Evaluating Veto-Only Vision–Language Monitoring in Deterministic Bimanual Manipulation.” It names decision authority without claiming demonstrated useful monitoring. The authoritative review is now available; author approval is still required before adopting a revised frozen title.
- **Abstract:** introduce the veto-only authority before reporting success. Replace any implication of nominal task-success enhancement with compatibility, unnecessary veto under isolated input shift, and unresolved useful-veto discrimination. Separate deterministic recovery and its historical revision. Retain simulation-only, one-task and one-checkpoint contrast limits.
- **Introduction:** motivate decision authority and monitor validity, not learning as a prerequisite for executing this canonical task. Explain why lack of clean improvement is structurally expected, rather than excusing it as an underpowered benefit test. Position useful monitoring as open and cite existing monitoring/replanning approaches fairly.
- **Methods:** use the exact active-phase label and authorization equations in [boundary semantics](vla-label-and-boundary-semantics.md); distinguish online completion bookkeeping from independent physical certification; disclose fixed runtime text and token-order limits.
- **Results/Discussion:** retain historical numbers and protocols. Separate invalid-state detection from photometric corruption of valid states, model-seed variation from environmental uncertainty, and diagnostic readiness from corrective efficacy. New results may appear only after separate authorization and execution.
- **Conclusion:** report a restricted integration/evaluation contribution and a specific negative gate-induced failure; do not claim useful monitoring, physical safety, general planning, learned motor execution or recovery-ranking superiority without new evidence.

The closest-work comparison supports an auditable, narrow measurement contribution: an explicit authorization rule and an isolated gate-input intervention linking predictions, legal sets, stop decisions and independently evaluated outcomes. It does not establish that hybrid architecture, monitoring, recovery or failure evaluation is new. See [closest systems](closest-work-comparison.md).

## Decision before any execution

A is highest value because its target endpoint is missing. Its physical-intervention and matched-state harness must first be engineered and independently validated under subsequent authorization; the draft is not ready to run. B is a bounded replication of the main negative mechanism across the existing five fits. C is lower priority: document the current policy equivalence first, and approve an order-sensitivity study only if that narrower question is needed. None of these studies is required merely to correct misleading wording or reconcile existing populations.
