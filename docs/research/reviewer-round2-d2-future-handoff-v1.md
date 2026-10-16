# Experiment D — future annotation, analysis and reporting handoff v1

Prepared 2026-10-16 (Asia/Seoul). Status: **SAFE PREPARATION ONLY — SCIENTIFIC RESULTS PENDING**.

This document specifies future interfaces and eligibility gates. It grants no
annotation, adjudication, inference, analysis or publication permission. Only
source, tests and protocol/document metadata were reviewed for this handoff;
human response stores, identities, private maps, predictions and raw outcomes
were not opened. No agreement calculation, scientific estimate or figure was
produced. Current execution blockers and the mandatory author checkpoint remain
in the [D2 readiness report](reviewer-round2-d2-readiness-v1.md); the proposed
[sequencing review](reviewer-round2-d2-sequencing-review-v1.md) changes no D1
annotation-before-prediction requirement.

## 1. Genuine human completion and annotation freeze

The existing public-package check is:

```bash
python scripts/run_mise_annotation_ui.py --check-inputs
```

It checks public inputs only. This handoff did not rerun it or touch the running
service. After both genuine humans finish, a separately authorized project-lead
handoff may use the existing private completion check:

```bash
python scripts/run_mise_annotation_ui.py --verify-responses
```

Use the same `--workspace` argument as the active service if its workspace is
nondefault. Keep terminal output private. Do not rerun `--setup`, reset drafts,
overwrite completed responses, copy one person's responses to the other, or
restart an active service as part of this preparation.

The underlying pure interface is
`reviewer_round2_d_stage1_annotations_v2.validate_template_or_response(document,
package, package_sha256=..., expected_rater_id=...)`. It requires the exact v2
schema, original instructions and package binding; every assigned opaque ID
exactly once; category, cue, visibility and nonempty rationale; caller-confirmed
human identity; and an explicit independence/blinding attestation. A completed
`OBSERVABILITY_UNDETERMINED` or `uncertain` response is a valid human response,
not an unanswered template or a scientific eligibility finding. Null fields
belong only to the unanswered template state. See
[validator source](../../src/mise/reviewer_round2_d_stage1_annotations_v2.py),
lines 89–149.

`AnnotationStore.completed(role)` additionally binds the immutable response to
its locked draft and completion receipt, original public-package hashes,
configured identity, byte count and validator PASS. The launcher is therefore
not a purely read-only filesystem operation: store initialization can publish
an absent initial integrity binding, and a validated crash recovery can finish
a missing receipt. Review the existing workspace state under the lead's access
before using it. See [store source](../../src/mise/annotation_ui_store.py),
lines 361–386 and 468–505. Neither this code nor two logins independently proves
attendance, genuine staffing or blinding; the project lead must confirm those
facts without disclosing one person's responses to the other.

The freeze handoff must preserve original response bytes and their receipt
hashes, each original package/rubric binding, the distinct confirmed human
identities, independent attestations, and any subsequent blinded adjudication
as separate immutable evidence. Private identity records stay outside public
reports. Completion of each form alone is not the required annotation freeze.

## 2. Agreement and blinded adjudication: concrete integration gap

The two exported packages deliberately share the same opaque ID set but use
different domain-separated presentation orders. They must be aligned by
`opaque_id`, never row position; their package byte hashes bind each person's
own original ordering. This is established by
`reviewer_round2_d_stage1_annotations.build_blind_packages`, lines 134–153,
without opening either human's responses.

The existing pure reconciliation interface is
`reviewer_round2_d_annotations.validate_human_annotations(package, first, second,
adjudication=None, staffing=...)`. It compares category, cue and target visibility;
requires two distinct declared humans; requires a distinct declared blinded
adjudicator for an unresolved disagreement; and retains both original labels
and the adjudication. Missing answers and unresolved disagreements remain
incomplete. An undetermined final category remains ineligible for the
observability-dependent analysis even though the v2 form is validly completed.
See [annotation source](../../src/mise/reviewer_round2_d_annotations.py),
lines 81–130. The existing function implements agreement checking and
reconciliation, not a standalone inter-rater agreement statistic.

The legacy CLI is `scripts/annotate_reviewer_round2_d.py validate`, with required
`--protocol`, `--mode`, `--input`, `--output`, `--first-rater`, `--second-rater`
and optional `--adjudication`. It authorizes `analysis` before opening inputs,
but lines 68–72 require every returned form to bind the same input package
hash. That wrapper is not a ready handoff for the separately ordered v2
packages. **Do not rewrite the originals or their package hashes to satisfy it.**

A future additive, reviewed ingestion layer must validate each v2 response
against its own original package and independently confirmed identity, verify
the packages' matching opaque-ID/image/boundary content, preserve both original
hash bindings, and align derived records by opaque ID before reconciliation.
It must preserve uncertainty and missingness, reject duplicates and changed
packages, and freeze the original and derived provenance before predictions.
Synthetic tests must cover opposite orderings, distinct package hashes,
disagreements, undetermined responses and missing IDs before real use.

Any agreement report must use the independent **pre-adjudication** responses,
retain separate category/cue/visibility comparisons and assigned/completed
denominators, and distinguish agreement from physical validity or model
accuracy. No agreement threshold, chance-corrected coefficient or exclusion
rule is added here. Adjudication preparation must expose only opaque image,
boundary definition and frozen rubric; assignment, physical truth, predictions
and future outcomes remain hidden. Preserve original rationales and the
adjudicator's separate decision rather than editing an original response.

## 3. D1 prediction and analysis handoff

D1 final-test inference remains blocked until the labels, rubric, independent
human responses and required adjudication are frozen and a separate authority
explicitly enables it. The existing inference interface is
`scripts/infer_reviewer_round2_d_boundary.py` with `--protocol`, `--mode`,
`--manifest`, `--output`, `--checkpoint`, `--checkpoint-sha256`, optional
`--original`, and `--device`. Its `model_authority("inference", population="d1")`
gate precedes `infer_boundary`. This document supplies no scientific command
with activated authority or output destinations.

The guarded analysis interface is `scripts/analyze_reviewer_round2_d.py` with
`--protocol`, `--mode`, `--input` and `--output`. Scientific input must be a
`mise.D.analysis.bundle.v1` bundle whose exact path/hash appears in committed
`analysis_input_seals`. It must declare scientific purpose and the requested
`analysis` value (`d1`, `d2` or `d3`). Each bound input descriptor contains
exactly `path` and `sha256`; the CLI checks bytes before joining inputs. For
D1/D3, inputs are `boundary_manifest`, `predictions`, `validated_annotations`,
`private_annotation_map` and applicable `continuations`. The annotation
ingestion gap above must be resolved first. Future authority must bind the
actual staffing and freeze, not historical unresolved staffing defaults.

`merge_analysis_inputs` validates record/source/boundary/assignment identity,
native image and decoded RGB hashes, model/fit/checkpoint identity, duplicate
prediction shards, opaque-ID mapping and continuation identity. It requires
final-test records for scientific analysis; unknown truth is never inferred
from a prediction. Private mapping is used only inside the authorized analysis
handoff, never in the annotator interface. See
[analysis CLI](../../scripts/analyze_reviewer_round2_d.py), lines 14–115, and
[join implementation](../../src/mise/reviewer_round2_d_analysis.py),
lines 472–539.

`analyze_d1` and `primary_eligibility` preserve the registered clean B3
visible-pair endpoint. All 50 assigned sources 14131–14180 must have both B3
branches generated with known truth, complete observability annotations and
the full P0/P1/V0/V1 × five-fit prediction panel. The qualifying pair requires
VALID sham and INVALID isolated drawer-current-open target loss that is
current-image observable. At least 30 pairs must qualify. Incomplete B3
accounting withholds the primary estimate; it cannot be replaced by an
available-case endpoint. B5 remains separate and does not block B3 merely by
missingness, although an integrity failure blocks inference.

The primary contrast is clean V0 minus P0 balanced monitoring accuracy, with
equal weighting across the fixed five fits within source and then qualifying
sources. Interpretation remains the supervision-target plus required
output/readout bundle. The registered 10,000 joint assigned-source-cluster
draws use seed 271828 and linear percentile pointwise intervals. Retain both
branches, boundaries, all fits/cells/contrasts and frozen eligibility together;
do not bootstrap fitting seeds. Undefined replicates are reported and withhold
the interval; constant draws retain empirical percentiles but withhold a
population CI. Secondary effects remain descriptive pointwise comparisons,
without equivalence or familywise confirmatory claims. See protocol
`primary_analysis` and analysis source lines 206–350.

## 4. D2 analysis stays under separate authority

D2 execution approval, if later granted, does not authorize inspecting or
analyzing scientific outcomes. The analysis CLI's D2 bundle requires hash-bound
`worker_entries`, each containing episode, completion and parent-exit
descriptors; unverified aggregate `episode_shards` are rejected.
`normalize_d2_worker` checks generated/closed status, cleanup, observed Boolean
success, exact identity, completion-to-episode binding and parent exit/reap.
The new runtime publishes the flattened identity, seed, closure flag and
parent `verified.result` alias required by that existing normalizer as well as
its stronger nested identity and lifecycle evidence. A future authorized
handoff must first demonstrate end-to-end synthetic normalization of those
exact artifacts, including an early zero-step gate rejection and invalid
lifecycle negatives; field inspection alone is not that integration test.

Only the separately sealed complete registered population may enter
`analyze_d2`: environments 15001–15030, fits 42/123/2026/3407/7777, original and
augmented panels, contrasts 1.0/0.5/0.25. The estimand is the per-contrast
equal-five-fit mean paired task-success difference, augmented minus original,
over all 30 assigned environments. The independent unit is the environment;
the registered bootstrap is **10,000 joint environment-cluster draws, seed
271828**, retaining all paired panels, fits and conditions together. Required
unknown outcomes withhold that condition's effect and interval; integrity
failures withhold effects. Report per-fit paired transitions and unknown pairs.
No retry, replacement, fit-seed bootstrap, available-case substitution,
equivalence claim or outcome-driven amendment is permitted. See protocol
`d2.quantitative_comparison` and analysis source lines 351–416.

## 5. D3 one-shot projection interface

D3 needs its own approved analysis bundle and exact source-bound
`mise.D.trajectory-equivalence.v1` proof. The guarded CLI requires passed checks
for identical actions, physics, clock and evaluator, and no later model calls;
the proof must match the analysis authority's source hashes. Existing
non-study validation is limited evidence for that registered contract, not a
claim of global determinism or a substitute for checking the actual binding.

`project_d3(records, assigned_sources=D1_TEST, trajectory_validation=...)`
joins each once-only observed schedule continuation to one boundary decision.
An accepted decision can reuse its observed suffix only with the bound
trajectory proof. A rejection means terminate-only task noncompletion; its
future physical state stays `UNOBSERVED`. Missing accepted suffix/proof means
the projection is withheld. This is descriptive policy accounting, not new
executed gated rollouts. No additional continuations are collected for this
handoff. Recovery increments, control steps and simulation time remain
observed suffix quantities; no safety benefit or scalar utility is defined.
Inference wall time, continuation wall time and whole-worker lifecycle time
must retain distinct scopes, and unknown costs remain unknown. See protocol
`d3` and analysis source lines 419–469.

## 6. Pending results section and concrete figure specifications

Every item below is **PENDING**. These are specifications only: no chart file,
rendered empty axes, synthetic scientific illustration, numeric result or
manuscript result claim has been produced.

| Pending results section | Required evidence and reporting scope |
| --- | --- |
| Assignment, integrity and exclusions | Immutable stage seals and lifecycle accounting; distinguish assigned, generated, unreached, technical missing, integrity failure and scientifically eligible populations. |
| Human annotation and observability freeze | Genuine staffing confirmation, two preserved responses, package bindings, pre-adjudication comparisons, unresolved categories and separate blinded adjudication; no model-informed label edits. |
| D1 primary endpoint | Primary eligibility decision first; clean V0−P0 estimate/interval only if eligible, with complete denominators and interval-withholding reasons. |
| D1 secondary responses and deployment metrics | Other registered contrasts, all five image factors, fixed-fit mean/range, valid acceptance and invalid rejection; B3/B5 and observability strata kept separate. |
| D2 closed-loop comparison | Separate execution and analysis authority, all registered lifecycle records, paired transitions, environment-cluster effects and missingness by condition. |
| D3 descriptive consequences | Accepted suffix proof, rejected unobserved future, observed costs and success forgone; explicit distinction between projection and executed rollout. |
| Limits and scope | Fixed fit panel, conditional visible-pair population, missing/undefined support, pointwise secondary uncertainty and no equivalence/safety/utility inference. |

| Figure specification | Inputs, axes and display rules |
| --- | --- |
| Annotation agreement panels | Three pre-adjudication confusion matrices keyed by opaque ID: category, cue and target visibility. Rows are first human choices, columns second human choices, cells are actual counts. Preserve the four registered categories and all uncertainty choices; show missing/uncompleted counts separately. Produce only after authorized private ingestion; omit identities and item-level rationale. |
| D1 clean primary contrast | A point and eligible interval for V0−P0 on a horizontal percentage-point axis with a zero reference. Caption states the conditional B3 visible-pair endpoint, fixed five-fit weighting, qualifying/assigned denominators and cluster method. If blocked or interval withheld, publish the actual gate reason instead of drawing a fabricated estimate or interval. |
| D1 contrast-response panels | Horizontal axis is the five registered image factors 1.0, 0.8, 0.5, 0.375, 0.25. Separate registered effect panels use percentage points on the vertical axis and the same frozen qualifying population; B5/descriptive strata use separate panels. Fixed-fit ranges must be labeled as ranges, not population confidence intervals. |
| D2 paired completion comparison | Three point/interval positions labeled contrast 1.0, 0.5, 0.25; horizontal axis is augmented-minus-original task-success percentage points with a zero reference. Pair it with a table of both-success, augmented-only, original-only, both-failure and unknown counts for each fit/condition. Caption specifies 30 environments and the registered joint environment bootstrap. Missing conditions display their withholding reason, not zero. |
| D3 consequence accounting | Separate panels for B3 and B5 at clean contrast; tabulate valid false veto, invalid continuation, schedule success forgone, observed recovery increments, control steps avoided and simulation seconds avoided. Other factors remain separate secondary projections. Preserve unknown future/cost cells and label all reused suffix outcomes as projections. Do not combine unlike costs into a score or label rejected states safe. |

All eventual tables and figures must name their sealed input and output hashes,
authority version, population/denominator, units, uncertainty method and
withholding status. No real figure data may be assembled under the current
preparation permission. This file leaves all historical protocols, scientific
code and evidence unchanged.
