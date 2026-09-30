# Authoritative independent pre-submission review

User-supplied source for the revision plan; received 2026-09-30. Original attachment: `/root/.codex/attachments/4cc4a318-2c54-4c02-9200-0efcde72c387/Pasted text.txt`.

Original attachment SHA-256: `d55b47bd665d762861249d706980d5ed60f77e418b59f76648c5b9070c703dc4`. The complete text below is preserved verbatim with only CRLF-to-LF newline normalization. The reviewer wording is not an assertion that every concern is already resolved. Responses and evidence assessments are separately identified in [the revision plan](independent-review-revision-plan.md).

```text
AUTHORITATIVE NUMBERED REVIEW ITEMS

Treat the following W1–W11, A1–A5, R1–R4 and F1–F10 as the exact reviewer
concerns for the pending revision memo. Do not invent mappings.

============================================================
W1. THE CENTRAL UNRESOLVED QUESTION IS WHAT USEFUL CAPABILITY THE
LEARNED GATE ADDS
============================================================

This concern is deeper than the observation that clean success does not
improve.

Under the matched deterministic execution described in the paper, the gate
can either authorize the same next action that the ungated executor would
perform or permanently stop further execution.

Consequently, assuming the gate does not otherwise change physical timing or
trajectories:

    A completed gated success must also be an ungated success.

In other words, this veto-only architecture cannot create additional completed
tasks relative to the unchanged executor. It can preserve completion or
prevent it.

This is a deduction from the described architecture, not an additional
experimental finding.

The paper should therefore not organize the scientific value of the gate
around an improvement in completion rate that this architecture does not
enable. Its potential value would instead lie in identifying genuinely
inappropriate continuation, avoiding unnecessary execution, or providing
useful abstention.

The present evidence demonstrates unnecessary stopping under strong contrast,
but does not demonstrate beneficial stopping when the physical or semantic
state actually makes continuation inappropriate.

Required revision:
Choose a clear scientific objective.

One option is to evaluate the gate as a monitor, measuring both correct
rejection of invalid states and incorrect rejection of valid states.

Another option is to retain an explicitly negative systems-analysis paper,
but establish a sufficiently novel and transferable lesson about evaluation
or failure mechanisms.

A positive gate result is not mandatory for publication. A clear, substantive
scientific payoff is.

============================================================
W2. NOVELTY IS ASSERTED MORE CLEARLY THAN IT IS ESTABLISHED
============================================================

The proposed novelty consists primarily of audited integration and separation
of classification, authorization, and physical completion.

This is coherent, but the supplied files do not contain the actual related-work
analysis needed to establish how this differs from the closest existing
systems. The dossier refers to a 24-reference bibliography elsewhere; that
bibliography is not presented here.

I therefore cannot conclude that the approach is already known. Equally, I
cannot verify the claimed distinctiveness from the supplied materials.

Required revision:
Provide a focused comparison with the closest work on hybrid execution,
task-progress monitoring, constrained authorization, verification, and
recovery.

The comparison should identify differences in learned authority, available
inputs, feedback, task scope, failure interventions, and physical evaluation—
not merely compare headline success percentages.

The main contribution should answer:
"What can another researcher now understand, measure, or implement that was
not adequately established before?"

Transparency and careful auditing strengthen credibility, but they do not
substitute for this answer.

============================================================
W3. PROGRESS CLASSIFICATION AND NEXT-ACTION PREDICTION NEED A MORE
PRECISE FORMAL DEFINITION
============================================================

The model predicts 1,1,2,3,5,5 at boundaries where the registered eligible
phases are 1,2,3,4,5,6. Four decisions are accepted because the prediction
matches the latest completed phase.

This may be entirely reasonable for a visual progress recognizer. However,
the method must define whether a training label denotes the currently visible
state, the active controller phase, the last completed phase, or the next
action.

Otherwise, the same prediction can appear correct under one interpretation
and incorrect under another.

Required revision:
Define the labeling function and boundary timing mathematically.
Show representative labeled images around each transition.
Explain when the two-route acceptance rule was fixed relative to model
development and evaluation.

Do not interpret completed-phase acceptance as evidence that the network
independently selected the next skill.

============================================================
W4. THE RUNTIME LANGUAGE INPUT IS INSUFFICIENTLY EXPLICIT
============================================================

The manuscript should show the exact text supplied at each of the six gate
calls.

Is it the complete user instruction throughout the episode, or a phase-specific
command provided by the deterministic scheduler?

A scheduler-provided command can indirectly convey phase context, even when
the network has no explicit DAG input. That would not automatically invalidate
the method, but it changes the interpretation of what the model infers from
vision and language.

Also, incompatible-command examples labeled WAIT test command compatibility.
They do not necessarily test recognition of a physical failure or a genuinely
blocked manipulation state.

Required revision:
Provide the runtime command sequence, command-generation procedure, and exact
semantics of WAIT/BLOCKED.

============================================================
W5. THE LANGUAGE ENCODER HAS A STRUCTURAL LIMITATION
============================================================

With the described mean-pooled token embeddings and no positional encoding,
commands containing the same token multiset receive the same pooled text
representation.

For example:
"place the spoon left of the fork"
and
"place the fork left of the spoon"

cannot be distinguished by this text representation alone.

This is an architectural deduction, not an observed failure in the reported
experiments.

The existing bounded-command framing is appropriate. Broader relational or
compositional language claims would require a different encoder and
corresponding evaluation.

============================================================
W6. THE GRAPH MECHANISM SHOULD REMAIN EXPLICITLY SCHEDULE-SPECIFIC
============================================================

The use of max(completed IDs 1...6) as the latest completed phase works with
the registered monotonically ordered execution schedule.

It does not automatically generalize to arbitrary DAG execution, where
numerical node order need not match completion order.

Similarly, the six gate calls for seven symbolic nodes should remain explicit:
mug node 7 is handled within the initial parallel group, not by an
independently evaluated learned decision.

This is a scope limitation, not necessarily an implementation error.

============================================================
W7. THE STRONGEST RECOVERY RESULT DOES NOT ESTABLISH THE VALUE OF THE
LEARNED GATE OR ISOLATE ADAPTIVE RANKING
============================================================

The increase from 15/100 to 96/100 is substantial within the historical
matched block. However, it is a result for deterministic recovery, not a
contribution attributable to learned progress gating.

Furthermore, the direct-only and cautious-only conditions replace the entire
recovery registry, including removal of the fork correction.

Thus, the ablation changes which corrective actions are available, not only
how the supervisor ranks them.

Required revision:
Compare ranking strategies with the same complete registry, camera-derived
parameters, attempt budget, and episode budget.
Useful controls include a fixed ordering and a state-aware ordering.

Keep the existing registry-restriction experiment, but describe it as such.
The 96/100 versus 93/100 comparison does not establish superiority over the
cautious-only configuration.

============================================================
W8. THE CLASSIFIER'S INDEPENDENT TEST COVERAGE REMAINS NARROW
============================================================

The original test set contains four represented trajectories.
The fresh holdout improves this to 24 represented trajectories, but all
represented sources are conditioned on successful physical source verification.

This is particularly important for a gate intended to identify when execution
should not continue: unsuccessful and abnormal states are not adequately
characterized by a dataset of successful trajectories.

Exact image-hash separation establishes absence of exact duplication. It does
not establish diversity of task structure or absence of simpler phase cues.

Required revision:
Add a held-out set of genuinely failed or blocked states, together with valid
states that should still be accepted. Evaluate at actual authorization
boundaries, not only over all sampled frames.

Include image-only and text-only models, plus a simple deterministic or
schedule-based monitoring control where applicable.

Clarify what the conspicuous scene colors and markers represent, whether they
occur in model inputs, and whether phase recognition depends on them. Their
presence alone is not evidence of leakage.

============================================================
W9. CLOSED-LOOP ROBUSTNESS IS DEMONSTRATED FOR ONLY ONE CHECKPOINT
============================================================

The offline strong-contrast results vary substantially across model seeds, but
the closed-loop contrast experiment uses model 2026 only.

An especially interesting detail is that this model has 80.377% offline
strong-contrast accuracy—the upper end of the reported model range—yet obtains
0/30 closed-loop successes under that intervention.

This is a useful demonstration that aggregate offline accuracy does not
identify reliability at critical authorization boundaries.

However, it remains a one-checkpoint result.

Required revision:
Run the targeted clean/moderate/strong contrast comparison for all five frozen
checkpoints. Report the first rejected boundary, predicted class, legal
classes, and physical outcome for each seed.

Add at least one complementary intervention involving an actual invalid task
state, rather than only a corrupted image of an otherwise executable state.

============================================================
W10. THE LEARNED-POLICY COMPARISON IS NOT AN ADEQUATE BENCHMARK
============================================================

The two ACT candidates are each evaluated on the same single smoke environment,
and the logs do not bind the evaluated checkpoint bytes.

These results cannot support a comparative claim that MISE outperforms ACT or
contemporary learned manipulation policies.

The paper already acknowledges this, which is appropriate.

A large end-to-end policy benchmark is not automatically required for this
paper's narrow monitoring claim. More relevant comparisons are alternative
progress estimators, authorization rules, and deterministic monitors under an
identical physical controller.

Keep ACT as development history or rebuild it as a properly matched benchmark.
Do not give it the rhetorical role of a strong baseline.

============================================================
W11. PHYSICAL ROBUSTNESS AND HANDOFF FINDINGS NEED BOUNDED
INTERPRETATION
============================================================

The position, mass, and friction envelopes expand together.
Therefore, the severity study measures a combined operating-envelope boundary,
not the isolated effect of each parameter.

The visibility fallback result shows that bypassing insufficient visibility
alone did not rescue complete tasks. It does not show that perception is
unimportant.

Likewise, the selected handoff traces identify a dominant failure pattern
within those cases, not a population-wide causal explanation.

Factor-specific experiments are necessary only if the manuscript wants stronger
causal claims than these bounded conclusions.

============================================================
A1. THE PRINCIPAL REPORTED PAIRED-TEST CALCULATIONS ARE CONSISTENT
============================================================

Recomputing the exact two-sided McNemar/binomial tests from the reported
discordant pairs gives:

Comparison                         Gains / losses    Exact p
Adaptive vs none or blind retry        81 / 0        8.27e-25
Adaptive vs direct-only                 10 / 0        0.001953125
Adaptive vs cautious-only                3 / 0        0.25
Gated dwell vs baseline                  7 / 2        0.1796875
Strong contrast vs clean                 0 / 29       3.72529e-9

These calculations agree with the reported values. This checks numerical
consistency, not the authenticity of the underlying logs.

The reported Wilson intervals for the contrast outcomes and readiness
sensitivity/specificity are also consistent with the stated counts.

============================================================
A2. THERE IS AN UNRESOLVED MAPPING BETWEEN READINESS COUNTS AND
INTERVENTION COUNTS
============================================================

The readiness confirmation table reports:

    TP = 56, FP = 0, TN = 27, FN = 10.

This implies 66 certified positive cases among 93 reached episodes:

    TP + FN = 56 + 10 = 66.

The fresh dwell comparison reports baseline certification of 68/93.

These may describe different runs, revisions, or endpoint definitions.
They are not necessarily contradictory. However, the supplied presentation
does not make the mapping sufficiently explicit.

A related clarification concerns 37 predicted-not-secure cases from the
confusion matrix versus 33 gated dwell insertions.

Required revision:
Identify the exact seed populations, controller revisions, labels, and decision
rules behind these quantities. If they refer to the same baseline outcomes,
reconcile or correct them. If they refer to different experiments, make that
distinction visible in the table and caption.

This is particularly important because traceability is a central claimed
contribution.

============================================================
A3. UNCERTAINTY SHOULD FOLLOW THE CORRECT EXPERIMENTAL UNIT
============================================================

The 97.333% +/- 0.013 percentage-point result summarizes variation across five
fitted models. It is not a confidence interval over new trajectories or
environments.

Add trajectory-level uncertainty for offline evaluation and paired effect
intervals for matched intervention comparisons.

Do not treat the 350 clean episodes as 350 independently sampled environments,
or the 1,500 gate calls as independent robot trials.

For perspective, a Wilson interval calculated from 47/50 is approximately
83.78% to 97.94%. The point estimate is useful, but the environment-level
precision remains limited.

============================================================
A4. PRESERVE THE DISTINCTION BETWEEN FAILED CONFIRMATION AND NO EFFECT
============================================================

The dwell experiment did not meet its primary efficacy criterion.
This does not prove that dwell has no effect. Conversely, the positive point
estimate does not establish effectiveness.

The paper handles this distinction appropriately. Retain the primary endpoint
and avoid replacing it with whichever secondary outcome looks most favorable.

============================================================
A5. PRESERVE THE DISTINCTION BETWEEN 30 STOPS AND 29 ADDED FAILURES
============================================================

All 30 strong-contrast episodes reject, but one matched environment already
fails physically in the ungated and clean conditions.
The intervention therefore creates 29 additional task failures.

The later physical outcomes of stopped episodes are unobserved; they should not
be assigned successful or failed handoff labels as though those phases had
actually executed.

============================================================
R1. A READABLE RESEARCH NARRATIVE IS NOT YET A REPRODUCIBLE METHOD
============================================================

The supplied documents explain the system's organization well, but do not give
a complete reproduction recipe.

The final manuscript and supplement should provide:

Simulation and control:
Simulator/version, robot and gripper models, simulation time step, control
frequency, relevant contact settings, calibration procedure, camera-based
object localization, and actual randomization ranges with units.

Success and failure:
Exact online and independent scoring thresholds, support/release/stability
predicates, collision and timeout definitions, and the conditions under which
an episode is classified as unreached.

Learning:
Optimizer, learning rate, batch size, training duration, checkpoint selection
rule, class-weight formula, augmentations, vocabulary, unknown-token handling,
and initialization.

ImageNet normalization should not be treated as specifying whether the visual
backbone was pretrained or which layers were fine-tuned.

Recovery:
The full candidate registry, feasibility tests, parameterization, ranking
equation, and origin of the declared success estimates.
Explain the units or normalization used when duration and cost are added in the
ranking expression.

Readiness:
The sampling frequency and time span represented by the final ten gripper
samples. Confirm that the feature is available before the intervention decision
it is intended to inform.

============================================================
R2. DIFFERENT EXPERIMENTAL REVISIONS NEED A MASTER MAPPING
============================================================

The recovery, severity, handoff, classifier, clean closed-loop, contrast, and
hardware studies do not all share the same population, controller revision, or
model provenance.

Provide one experiment-index table containing:
study ID, seed set, software revision, checkpoint hash, outcome definition,
protocol-freeze date, and available artifacts.

This would prevent readers from treating 96/100, 91/100, and 47/50 as
interchangeable estimates of a single unchanged configuration.

============================================================
R3. REPORTED AUDITS SHOULD BE EXTERNALLY INSPECTABLE
============================================================

The words "frozen," "audited," and "preregistered" should be linked to
inspectable manifests, configurations, timestamps, and artifacts.

Separate historical exploratory studies from later frozen confirmations.
The retrospective organizing hypothesis should not be presented as a globally
preregistered hypothesis.

Where artifacts are unavailable, state exactly which claim cannot be
independently reproduced.
Do not imply that archiving summary numbers repairs missing evaluated checkpoint
bindings.

Keep the unsupported development readiness AUC omitted unless its provenance
is recovered.

============================================================
R4. RUNTIME EVIDENCE SHOULD REMAIN SECONDARY UNLESS UPDATED
============================================================

The current prediction timing includes preprocessing but excludes rendering and
model loading. The Intel/OpenVINO measurements use a different, legacy
classifier and a prepared-input benchmark.

These are useful implementation measurements, but they do not establish
end-to-end task latency, real-robot deployment, or comparative task throughput.

For a deployment claim, benchmark the corrected frozen model and separate
cold-start timing, steady-state inference, acquisition, preprocessing, and
full-system timing.

============================================================
F1. ARCHITECTURE AND SCORING DIAGRAMS
============================================================

These are effective conceptual figures. Preserve the separation between runtime
verification and independent physical scoring.

In the final architecture figure, make the completed-ID feedback path explicit
and show precisely where a gate-only image transformation enters.

Ensure that "fail closed" means stopping authorization, not an unproven
guarantee about the physical safety of the terminal state.

============================================================
F2. DAG AND REGISTERED SCHEDULE
============================================================

The distinction between prerequisite edges and registered execution order is
important and is handled well.

Combine or closely align these figures in the manuscript so that readers can
immediately understand seven symbolic nodes, six execution phases, and six
learned gate calls.

Do not add schedule-order arrows to the prerequisite graph merely to make it
look sequential.

============================================================
F3. EXECUTION FRAMES
============================================================

The snapshots help readers understand the task. The identification of one
preselected episode and the explanation that the initial and phase-1 images
are identical are appropriate.

The eight-frame grid can remain in the main paper. The enlarged walkthroughs
are better suited to supplementary material.

The most useful additional visual evidence would be a time-aligned
successful-versus-failed handoff trace showing contact/retention events. More
static successful snapshots would add less scientific value.

The frames should not be presented as certifying contact history or estimating
a population success rate.

============================================================
F4. RECOVERY AND PHYSICAL PERTURBATION RESULTS
============================================================

The effect sizes and denominators are understandable. However, placing recovery
and severity results together risks encouraging comparison across different
seed blocks.

Keep the population distinction prominent. Reduce repetition of the
registry-ablation plot between nearby figures.

The visibility-fallback table is useful because it distinguishes fallback calls
from affected episodes and states that per-seed outcomes, not merely totals,
remain unchanged.

============================================================
F5. HANDOFF AND READINESS FIGURES
============================================================

The diagnosis/intervention separation is valuable.

Resolve the 66-versus-68 certification mapping discussed above.
Add explicit study labels to the diagnostic confusion matrix and the
intervention comparison.

Present the readiness threshold in rounded form in the prose, with the exact
machine-readable value in the configuration.

============================================================
F6. DATASET AND CLASSIFIER FIGURES
============================================================

The trajectory/image/record breakdown is essential and should stay.

The narrow heatmap range on p. 26 is disclosed, but the final caption should
continue to prevent small numerical differences from appearing like large
practical differences.

Retain the label "original-label agreement" for image swaps.
A collapse of agreement with the old label establishes sensitivity to changed
input, not correct recognition of the replacement phase.

============================================================
F7. OFFLINE OOD FIGURES
============================================================

These figures contain useful class- and trajectory-level detail, but the
plotting regions and labels are too small relative to the surrounding
explanatory boxes for a compact journal layout.

Enlarge the plots and move much of the commentary into captions.

Keep language sets categorical. For the asymmetric signed class-recall color
scale, use clear zero labeling and provide numerical values or a supplementary
table.

Preserve the distinction between model variability and trajectory variability.
Neither should be visually converted into independent replication of the whole
experiment.

============================================================
F8. CLEAN AND CONTRAST RESULTS
============================================================

These should be central main-paper results.

The complete clean outcome matrix is transparent, but a compact paired-outcome
table may communicate the main finding more efficiently, with the full matrix
in the supplement.

The contrast input examples and matched outcome table work well together.
Keep the legal set {3,4}, observed prediction 2, and one-checkpoint scope
visible.

============================================================
F9. RUNTIME, ACT, AND LEGACY HARDWARE
============================================================

These sections currently broaden the story more than they strengthen the
central contribution.

Move them to supplementary or implementation material unless they are updated
and directly tied to a manuscript claim.
Do not visually imply that the hardware timings and corrected closed-loop
evaluation concern the same model and protocol.

============================================================
F10. OVERALL ORGANIZATION AND WORDING
============================================================

The documents are effective review aids, but the journal manuscript should be
an argument rather than a catalogue of experiments and repeated warnings about
what is not claimed.

Use the main narrative:

progress estimation
→ constrained authorization
→ physical evaluation
→ observed agreement and failure boundaries.

Consolidate repeated caveats into precise captions and a focused limitations
section.

Minor editorial corrections:
The navigation references in the review PDF do not consistently match the later
clean/contrast section numbers.
The numbered narrative in the companion document starts at 5 rather than 1.
Audit cross-references and final figure numbering before submission.

The actual related-work section and bibliography still need review; their
completeness and citation accuracy cannot be assessed from the supplied
pointers alone.

============================================================
END OF AUTHORITATIVE NUMBERED REVIEW ITEMS
============================================================

Continue the previously requested planning phase now.

Do NOT run experiments yet.
```
