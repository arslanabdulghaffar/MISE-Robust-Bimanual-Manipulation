# Experiment D — post-annotation execution proposal v1

Prepared 2026-10-16 (Asia/Seoul). Status: **PENDING — PREPARATION ONLY; NO INFERENCE OR D2 EXECUTION AUTHORITY**.

This additive proposal describes two separately approvable future operations
after a reviewed annotation freeze. It creates no activated authority, changes
no historical protocol or guard, and makes no finding about the actual human
responses, adjudication, freeze or scientific eligibility. Those findings
belong in the separate annotation readiness record. All approval decisions and
new binding fields below remain `PENDING`; they are not fabricated hashes or
machine-readable execution permissions.

The frozen condition remains
`observability.labels_and_rubric_sealed_before_inference: true`, at line 433 of
the [review protocol](../../eval/research/reviewer_round2_experiment_d_protocol_v1.yaml).
Following that order does not require the proposed early-D2 exception. Preserve
the existing D2 v1 preparation, sequencing amendment and access/readiness
evidence unchanged. They describe a different, still-unapproved parallel route.

## A. Exact proposed scientific scopes

### D1 final-test boundary response grid

The fixed observation population is sources 14131–14180 × boundaries B3/B5 ×
sham/disturbance: 50 sources and 200 assigned records. The existing
[final-test completion report](reviewer-round2-experiment-d-final-test-completion-v1.md),
lines 69–85, records all 200 as generated; the future gate must reverify the
actual immutable seal rather than assume this historical report activates it.

The fit seeds are `[42, 123, 2026, 3407, 7777]`. The core response grid uses all
20 D1 checkpoints (P0/P1/V0/V1 × five fits) plus ten frozen D2 progress
checkpoints (five original non-augmented references and five selected augmented
fits), on the same 200 D1 records. It is not a D2 closed-loop experiment.
Every model receives all contrast factors `[1.0, 0.8, 0.5, 0.375, 0.25]` through
the unchanged native-RGB PIL contrast transform before preprocessing.

| Response-grid component | Models × records × factors | Expected prediction records |
| --- | --- | ---: |
| P0/P1/V0/V1 panel | 20 × 200 × 5 | 20,000 |
| Original/augmented progress references | 10 × 200 × 5 | 10,000 |
| Proposed core total | 30 × 200 × 5 | 30,000 |
| One model's complete shard | 1 × 200 × 5 | 1,000 |
| Clean slice of the core total | 30 × 200 × 1 | 6,000 |

These are assignment counts, not independent observations, completed inference
counts or evidence of adequate primary support. The independent D1 unit remains
the source cluster. The optional five image-only reference models would add
5,000 conditions, making 35,000; **they are excluded from this proposal** and
still require separate approval. The count and factor definitions are frozen
in protocol lines 109–124 and
[model code](../../src/mise/learning/reviewer_round2_d_models.py), lines 24–26
and 800–827. No new models, fits, thresholds, images or labels are proposed.

Within each model, preserve the frozen manifest record order and contrast-list
order. The additive [D1 preparation](../../eval/research/reviewer_round2_d1_inference_preparation_v1.yaml)
proposes fit order, then `[P0, P1, V0, V1, original_nonaugmented, D2_augmented]`,
then original record order and contrast-list order. Its canonical assignment
digest is `6fabb5227c72aa4eacd5b3f997548ffc353a1755384d7415e5f8f9eed086accb`.
The future reviewed wrapper must bind this order and exclusive output paths
before execution; this document does not claim that the existing per-model
CLI supplies a complete run supervisor.

### D2 fresh closed-loop episodes

The exact assignment is 30 environments 15001–15030 × five fits
`[42, 123, 2026, 3407, 7777]` × panels `[original, augmented]` × contrasts
`[1.0, 0.5, 0.25]`: **900 episodes**, 30 per environment and 300 per contrast.
Order is environment ascending, then the stated fit list, original before
augmented, then the stated contrast list. Only the learned gate's RGB input
changes; controller RGB, physical execution, graph, evaluator, recovery,
authorization semantics, 7,500-step budget and task-success definition remain
unchanged. The frozen operational contract is one worker at a time, with the
existing 900-second worker deadline and stop on technical/integrity failure.
Capacity seeds 15031–15050 remain unused. No retry, replacement, automatic
resume or outcome-driven selection is proposed.

The additive [annotation-first D2 preparation](../../eval/research/reviewer_round2_d2_annotation_first_preparation_v2.yaml)
retains the original 900-cell digest
`bd3ace3aee197e5fa0ca413bde2f543faab4d3785d25f4fd781f4e707a0663d5`.
Both preparation files keep every execution permission false and every
unverified prerequisite pending.

The independent D2 unit remains the environment seed. Neither this execution
proposal nor later execution approval authorizes the separate paired effect
analysis. Its registered 10,000 joint environment-cluster bootstrap draws and
seed 271828 remain unchanged for a separately authorized analysis stage. See
protocol lines 223–263 and
[D2 scope](../../src/mise/reviewer_round2_d2_execution_authority_v1.py),
lines 152–160.

## B. Necessary additive interfaces before either approval

The annotation prerequisite is a reviewed immutable freeze, not the UI Finish
button or two individually valid forms. Preserve each original package binding,
human response and receipt, confirmed independence/blinding, required distinct
blinded adjudication and derived provenance. Resolve the v2 independently
ordered package-pairing gap through a reviewed adapter without rewriting the
originals. Keep legitimate undetermined judgments and the actual completeness
and eligibility statuses. See the
[annotation handoff](reviewer-round2-d2-future-handoff-v1.md), sections 1–3.

| Interface requiring implementation/review | Required behavior; current limitation |
| --- | --- |
| Annotation-freeze admission | Verify the actual freeze and immutable source bindings before final-test inputs or model loads. Generic `authorize("inference")` currently has no annotation-freeze validator. Do not replace it with an unchecked Boolean assertion. |
| D1 selected-model admission | Bind every permitted checkpoint path, hash, family and fit to the selected registry entry or frozen original reference before deserialization. Existing `DRuntime` checks supplied bytes/namespace but does not itself match a supplied D checkpoint to its selected registry entry. |
| D1 historical seal bridge | Keep collection-authority/seal provenance separate from the new inference authority. `load_boundary_manifest` currently compares the historical seal's protocol hash with the active permit's hash. An additive bridge must verify both exact identities; never rewrite old seals to match a new authority. |
| D1 operation and output isolation | Permit only the explicit 30-model/200-record/five-factor grid and reviewed output manifest. Retain frozen preprocessing/readout. Reject other populations, models, optional diagnostics, arbitrary outputs, duplicate claims and reruns; preserve failure evidence and stop. |
| D2 annotation-first admission | Use a separately reviewed version that binds the actual annotation freeze and new approval. Current D2 v1 explicitly requires the proposed early-execution amendment and its hash; do not edit or bypass that guard to represent the new route. |
| Lifecycle and publication | Retain exclusive claims, source/checkpoint identity, sequential supervision, process cleanup/reap, durable result/log hashes, failure accounting and no retry/resume. Verify all assignments before publishing a completion seal. Unknown cleanup cannot become a completed scientific result. |
| Permission separation | D1 approval cannot activate D2, and D2 approval cannot activate D1. Collection, fitting, effect analysis, D3 projection, manuscript changes and optional image-only inference remain denied. Avoid enabling the generic execution flag as a substitute for narrowly checked operations. |

Relevant source locations: generic authority lines 159–195; model loader lines
242–290 and runtime lines 735–771; D2 authority lines 281–288, 322–338 and
382–422. Existing Stage 1 compatibility mapping explicitly rejects inference,
closed-loop execution and analysis at
[bridge lines 41–44](../../src/mise/reviewer_round2_d_stage1_bridge.py).

Before activation, synthetic tests must prove valid exact-scope admission and
denial for absent/mismatched freeze, incorrect historical seal, unselected
checkpoint, population/factor changes, unauthorized operation, changed source,
duplicate assignment and failed cleanup. Model/simulator imports and scientific
payload reads must remain denied in those tests. This proposal did not implement
those interfaces or run new tests, so **no scientific launch command is supplied**.

## C. Separate pending author decision templates

These are review forms in a Markdown document, not accepted authority schemas.
They contain no approval. A future author must review concrete implemented
guards, exact manifests and readiness evidence before giving an explicit
operation-specific decision. Completing one form does not approve the other.

```yaml
proposal_operation: D1_FINAL_TEST_BOUNDARY_RESPONSE_GRID_ONLY
author_decision: PENDING
explicit_approval: PENDING
author_identity_and_decision_time: PENDING
exact_approval_text_and_sha256: PENDING
reviewed_authority_version_path_and_sha256: PENDING
annotation_freeze_descriptor_and_validation: PENDING
final_test_manifest_and_historical_seal_bindings: PENDING
selected_30_model_descriptors_and_registry_binding: PENDING
ordered_assignment_output_manifest_sha256: PENDING
reviewed_guard_source_and_synthetic_test_bindings: PENDING
runtime_resources_backup_readiness: PENDING
committed_head_and_live_private_remote_verification: PENDING
proposed_scope:
  source_seeds: 14131-14180
  boundaries: [3, 5]
  branches: [sham, disturbance]
  assigned_records: 200
  model_families: [P0, P1, V0, V1, original_nonaugmented, D2_augmented]
  fit_seeds: [42, 123, 2026, 3407, 7777]
  models: 30
  contrast_factors: [1.0, 0.8, 0.5, 0.375, 0.25]
  expected_prediction_records: 30000
prohibited:
  - D2 closed-loop episodes
  - new training, model selection, collection or continuation
  - image-only or other extra models/populations/contrasts
  - scientific metric aggregation/effect analysis or D3 projection
  - retry, replacement, resume, overwrite or outcome-driven tuning
  - annotation changes or manuscript result upgrades
execution_authorized: false
```

```yaml
proposal_operation: D2_SCIENTIFIC_CLOSED_LOOP_AFTER_ANNOTATION_FREEZE_ONLY
author_decision: PENDING
explicit_approval: PENDING
author_identity_and_decision_time: PENDING
exact_approval_text_and_sha256: PENDING
reviewed_authority_version_path_and_sha256: PENDING
annotation_freeze_descriptor_and_validation: PENDING
selected_10_checkpoint_descriptors_and_full_registry_binding: PENDING
ordered_assignment_manifest_and_output_binding: PENDING
reviewed_guard_source_and_synthetic_test_bindings: PENDING
runtime_resources_backup_readiness: PENDING
committed_head_and_live_private_remote_verification: PENDING
proposed_scope:
  environment_seeds: 15001-15030
  fit_seeds: [42, 123, 2026, 3407, 7777]
  panels: [original, augmented]
  contrast_factors: [1.0, 0.5, 0.25]
  order: environment_then_fit_then_panel_then_contrast
  assigned_episodes: 900
  parallel_workers: 1
  control_step_budget: 7500
  worker_deadline_seconds: 900
prohibited:
  - D1 final-test or contrast-grid inference
  - new training, model selection, D1 collection or continuation
  - extra models, environments, contrasts or capacity-seed replacement
  - scientific metric aggregation/effect analysis or D3 projection
  - retry, replacement, resume, overwrite or outcome-driven tuning
  - annotation changes or manuscript result upgrades
execution_authorized: false
```

## D. Repository authentication and remaining readiness gates

At the source-only check on 2026-10-16 UTC, local HEAD remains
`c7afc27b8c5651ac149a0a45482b01ff37628179`, branch `research-paper`.
The existing dirty working tree includes prior UI edits and untracked
preparation/password-recovery files. No commit, push or repository reset was
performed. Preserve unrelated changes when preparing any later scoped commit.

The configured private research remote remains
`https://github.com/arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation.git`.
`GIT_TERMINAL_PROMPT=0 git ls-remote --exit-code research refs/heads/main`
returned 128 because HTTPS username prompting was unavailable. Live remote
HEAD and publication capability are therefore unverified, not evidence of a
different remote commit. The public `origin` is not a publication fallback.

Sanitized capability inspection found no installed `gh`, no configured
`credential.helper`, and no manager/manager-core/libsecret helper executable
on PATH. No effective helper for this research URL or `core.askpass` was
configured. The checked global/XDG Git configuration, gh host configuration and
usual plaintext credential files were absent; GH_TOKEN, GITHUB_TOKEN,
GIT_ASKPASS, SSH_ASKPASS and SSH_AUTH_SOCK environment settings were also absent.
Only presence/helper-type metadata was inspected; credential contents were not
opened or printed, and no authentication or installation was started.

A possible recovery route is an author-controlled private interactive terminal
with an approved GitHub CLI installation and working secure credential store.
The author can then use `gh auth login --hostname github.com --git-protocol https --web`,
follow the browser authorization privately, and use
`gh auth setup-git --hostname github.com` before repeating the read-only remote
check. These are authentication steps only, not permission to push or execute.
GitHub documents that CLI login can fall back to plaintext storage when a
credential store is unavailable; establish the intended secure storage before
using this route. Keep tokens/device codes out of chat, repository files and
remote URLs. See the official [login](https://cli.github.com/manual/gh_auth_login),
[Git credential setup](https://cli.github.com/manual/gh_auth_setup-git) and
[credential storage guidance](https://docs.github.com/en/get-started/git-basics/caching-your-github-credentials-in-git).

Remaining gates are the actual annotation freeze and its eligibility findings;
the reviewed additive interfaces above; matching scientific runtime and
renderer; checkpoint/source integrity; measured resources; verified private
backup and restoration; explicit separate author decisions; and unchanged
committed bytes independently matched to the live private research remote.
Previous runtime/backup reports remain historical observations until refreshed.
No status in this proposal turns those gates into PASS. Actual annotation
results and any later readiness changes must be recorded separately.
