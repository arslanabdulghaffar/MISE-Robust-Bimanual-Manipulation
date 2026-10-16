# Experiment D2 — prospective sequencing review v1

Date: 2026-10-16 (Asia/Seoul; measurements retain UTC timestamps). Status: **DRAFT_FOR_AUTHOR_REVIEW — NO D2 EXECUTION AUTHORITY**.

This is an additive, read-only scientific-state audit and proposed sequencing amendment. It permits no scientific worker, inference, outcome analysis, annotation decision, manuscript claim or alteration of historical evidence. The author's current mission permits preparation and requires a separate explicit checkpoint before the first scientific D2 worker. Existing review protocols and authorities retain their original bytes and permissions.

## Repository and evidence boundary

The inspected local branch is `research-paper`, HEAD `c7afc27b8c5651ac149a0a45482b01ff37628179`. The latest commit adds the two-annotator interface. The initial working tree already contained edits to the annotation launcher and guide, and unrelated untracked files; those are not scientific approval or new results. This review does not modify them or the active annotation service.

During this audit, `git ls-remote research refs/heads/main` failed with `could not read Username for 'https://github.com': No such device or address`. Therefore **current live-remote identity is not independently verified by this review**. Retained reports of earlier publication are historical evidence, not substitutes for a new live check. The execution checkpoint must resolve authenticated access to the private research remote, verify its identity, and verify exact approved committed bytes. No publication to the public hackathon repository is permitted.

All descriptors in the table below were rehashed locally and compared byte-for-byte with `HEAD`. Every comparison passed. The train/validation and final-test manifests were inspected for schema, identity, population and count metadata; no image was viewed. The continuation seal was inspected as descriptor metadata only; raw continuation outcomes were not parsed, and no task-success aggregate was computed. Human response stores, rater identities, credentials and the private annotation map were not opened.

| Bound file | SHA256 |
| --- | --- |
| `eval/research/reviewer_round2_experiment_d_protocol_v1.yaml` | `71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2` |
| `docs/research/reviewer-round2-experiment-d-design.md` | `3fc90b6e81d7e82ebe572f839d93037e314b9854da8fe0c15a6b4012376d1692` |
| `docs/research/reviewer-round2-experiment-d-stage1-author-approval-v1.txt` | `593f485dd164829ff4627bf2812bd094fed899437af3a239e26ad53cac0d224e` |
| `eval/research/reviewer_round2_experiment_d_final_test_execution_authority_v1.yaml` | `eb35543c77b3ac709110ceea1c7843b0d3af2b424f2ed4490b79ff97ee6a777c` |
| `artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json` | `8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d` |
| `data/reviewer_round2_experiment_d_v1/manifests/train_validation/records.json` | `81da0d4808c58ab0774a4f3939da289c1ef7e7fc302839dd1ff9709ab4b591f2` |
| `data/reviewer_round2_experiment_d_v1/manifests/train_validation/seal_audit.json` | `ee317ab8f47461627666ec6cf9f7ce37c565e6bcaf7f28492dcb70cd981dd1f2` |
| `data/reviewer_round2_experiment_d_v1/manifests/train_validation/stage1_audit.json` | `28237594a86c1583d45c1797613e80c3de837a8013e7c1ad3c906d8a527f8277` |
| `data/reviewer_round2_experiment_d_v1/manifests/final_test/records.json` | `40cedffbb542043aadc4f19a6df69a386d4dca6e316794ce3f847abe0c6e1d08` |
| `data/reviewer_round2_experiment_d_v1/manifests/final_test/stage1_audit.json` | `b61f0fc88760ad0a92b564c31b0a3964c4c13eb68ab466bc897b194788cb7307` |
| `data/reviewer_round2_experiment_d_v1/manifests/final_test/continuation_outcome_seal.json` | `b49ef4fa3b59bbf7047ca8e4ccfaa01afce0fe453d556c32faa17d9aafabc973` |
| `artifacts/research/reviewer_round2_experiment_d_stage1_final_provenance_v1.json` | `5ca07b1e38e356106c5e23d546ab7d3f28725ddb5fdeedb5d761c5c891636235` |
| `artifacts/research/reviewer_round2_experiment_d_stage1_final_test_accounting_v1.json` | `c232b10d11a41249b3b43388f1b597f2597f70eb11843c90966206e963e718fa` |
| `artifacts/research/reviewer_round2_experiment_d_stage1_training_remote_verification_v1.json` | `4934eca63a7fc622dedff622c041c577072af6d8b5d7b6d4b811c16487c75d59` |
| `eval/research/reviewer_round2_d2_commissioning_v2.yaml` | `9cda9b46cd69ba3b0258c95761ab9a852cfe2e5a45d6ba7f1b2aa6916c4156fd` |
| `artifacts/research/reviewer_round2_d_commissioning_v1/d2_commissioning.json` | `ba61a70e72a4fd41bdef36569edd7c52de4e39589a962e205baff021fac54864` |
| `artifacts/research/reviewer_round2_d_commissioning_v1/recovery_v2/seed_audit_v3.json` | `998fa78485f9fa1851fb585dde696e6f2f78952cd0a4ce379a3f964ce45d9080` |

## Current scientific state

The committed train/validation manifest contains exactly 130 assigned source clusters, 14001–14130, and 520 records: 400 TRAIN and 120 VALIDATION. Its committed audits report PASS. The complete model registry contains five fits each for P0, P1, V0, V1 and D2_augmented: 25 normal complete terminals, each with 12 epoch records, plus five frozen original D2 references. Registry freeze commit `513c946e8aabda016f99e4cb15409160dc79d2ac` and event 472 remain the historical selection barrier. Registry metadata confers no inference authority. Individual checkpoint payload existence and byte verification belong in the accompanying execution-readiness report; this sequencing review does not load or deserialize checkpoints.

The final-test manifest contains exactly sources 14131–14180 and 200 boundary records. The retained final accounting and provenance proof report 50 ordinary terminals, 200 generated branches, 200 once-only schedule continuations, zero duplicate continuations, zero final-test technical missing and zero integrity failures. The current Stage 1 ledger has 628 JSON events. Historical validation source 14128 remains `RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN`; its original outer exit and reap remain `UNKNOWN_NOT_DURABLY_RECORDED`. Nothing in this proposal repairs or relabels that history.

At inspection, `artifacts/research/reviewer_round2_experiment_d_v1/` contained only `operations/` and `stage1_ledger/`; the canonical scientific `d2/` namespace did not exist. The unchanged final provenance proof records zero final-test model inference, contrast inference, D2 scientific closed-loop episodes, D1/D2 effects and D3 projections. These checks establish no newer legitimate completion in the inspected canonical local state; they do not prove the absence of an unknown external execution or replace live-remote verification.

Six prior D2 **NON_STUDY_COMMISSIONING** workers did execute, on 1000013–1000018. Their report is PASS; all six parent exits are zero, reaped and completion-verified, with environment-close and controller-RGB flags. The report-to-parent, parent-to-completion and completion-to-episode hash chains were rechecked; all pass. Episode bytes were hashed without interpreting outcome fields. These workers used the frozen original seed-42 model and a synthetic training-smoke augmented checkpoint, not the five scientific augmented models. They are operational inference evidence, not any of the 900 scientific assignments, and must not be rerun merely to recreate existing evidence.

The user states that two genuine humans are independently annotating. This review does not independently verify staffing, progress, completion, independence or adjudication from that statement, UI files or an active server. Historical export-time staffing remained unresolved. The current private response stores and service remain untouched; no staffing field is silently changed and no AI annotation is substituted.

## Why an explicit sequencing amendment is proposed

The frozen [review protocol](../../eval/research/reviewer_round2_experiment_d_protocol_v1.yaml) contains the broad condition `observability.labels_and_rubric_sealed_before_inference: true` at line 433. The [design](reviewer-round2-experiment-d-design.md) likewise says “Before inference” at line 80. Primary-specific requirements at protocol lines 796 and 808 separately require complete pre-prediction annotations and all 50 B3 pairs. These narrower clauses do not silently cancel the broader wording.

The [Stage 1 author approval](reviewer-round2-experiment-d-stage1-author-approval-v1.txt), lines 165–205, mandates TRAIN/VALIDATION collection → seal → 25 fits → registry freeze/remote verification → final-test collection → final-test seal/blind export → STOP. It does not authorize a subsequent D2 stage. The [final-test execution authority](../../eval/research/reviewer_round2_experiment_d_final_test_execution_authority_v1.yaml), lines 66–78, leaves general inference, D2 scientific execution, effects and D3 permissions false.

Accordingly, D2 cannot proceed under the existing authorities. A narrow, versioned author-approved sequencing amendment should explicitly address the unqualified pre-inference wording instead of relying on an undocumented interpretation. The original protocol, labels, outcomes, model selection, scientific population and Stage 1 history must remain immutable.

## Proposed amendment scope, pending approval

Permit only the registered D2 closed-loop experiment to occur while the separate D1 human-annotation process continues. D2 uses new, disjoint environment seeds and ten already-frozen progress checkpoints; it consumes no D1 final-test images, physical labels, opaque-ID mapping, human responses, observability decisions or continuation outcomes. Its 30 assigned seeds are disjoint from the 180 D1 assigned seeds; the historical collision audit remains a bound reference and does not substitute for a refreshed current-state check.

The scope is exactly 15001–15030 × fitting seeds `[42, 123, 2026, 3407, 7777]` × `[original, augmented]` × contrast `[1.0, 0.5, 0.25]`: 900 episodes in that nested order. The independent experimental unit remains the matched environment. Capacity 15031–15050 remains unused, with no replacements, retries, panel selection, retraining or outcome-driven tuning. Only the gate's designated RGB receives the frozen contrast operation; controller observations, physical execution, graph, evaluator, recovery, authorization semantics, 7,500-step budget and task-success definition remain unchanged.

This exception must apply only to D2's fresh closed-loop gate calls and their lifecycle/integrity accounting. It must not authorize D1 final-test boundary inference, the five-factor D1-image response grid (including D2 models on those images), observability mapping/adjudication from model outputs, D1 primary or secondary effects, D2 scientific effect analysis, D3 projections, manuscript revisions, Experiment C or a second task. D1 labels, rubric, genuine independent human responses and any necessary blinded adjudication must still be frozen before D1 predictions; the original primary eligibility, complete-assignment, minimum-support, missingness and uncertainty rules remain intact.

New D2 outcomes, decisions, images, logs and aggregates must remain in a dedicated restricted namespace inaccessible to annotators. Do not attach that namespace to the annotation application or expose it through a static directory, public link, shared downloads or progress reports. Operational progress may report cell/lifecycle counts without scientific outcome totals. Existing OS-account access limitations must be acknowledged: owner-only modes alone do not isolate two people using the same unrestricted OS account. Actual access separation must be verified without reading or changing annotation responses or disturbing the active service.

An approval must bind the exact sequencing amendment, reviewed protocol, registry and selected checkpoint descriptors, 900-cell schedule, scientific sources/assets, actual supported environment, output roots and runtime safeguards. Only a separately approved, committed, pushed and live-private-remote-verified D2 authority may activate execution. This review is not that approval and does not change a false permission to true.

## Lifecycle and readiness limits

The existing [D2 runner](../../scripts/run_reviewer_round2_d2_closed_loop.py) already checks cell membership, exact canonical output identity, checkpoint bytes and authorization before a claim. It uses exclusive publication, records child startup, waits with the protocol deadline, verifies completion and result hashes, records parent reap, and raises on failure. Its frozen delegated executor closes its render audit and environment in `finally`; the wrapper publishes completion only after a successful return and RGB/direct-write checks. These are supported source and retained commissioning facts, not a guarantee against future native failure.

The runner is a per-cell interface: `scientific_queue()` declares order, but invocation membership alone does not enforce the previous cell's completion or a global sequential claim. It does not provide a durable outer supervisor/reap record or process-group isolation. Its `started.json` records the worker PID and purpose, and timeout handling terminates/kills the immediate child. Its closure assertion is source-order evidence, not independent OS cleanup telemetry. These limitations must be addressed by narrowly scoped additive lifecycle safeguards and synthetic failure tests before any scientific launch, while preserving the frozen scientific executor and evidence. Failure or unknown termination must stop the queue; no missing cell may be converted to physical failure or automatically resumed.

The [resource audit](reviewer-round2-experiment-d-resource-audit.md), lines 90 and 102, retains historical sequential D2 planning scenarios of 5.20 / 8.37 / 33.67 hours. They are estimates derived from historical clean/moderate normal-completion lifecycle timing, not measurements on the current host or guarantees. The six commissioning workers' 61.726-second envelope is not a valid extrapolation for the scientific models; the frozen protocol explicitly excludes fixture-checkpoint D2 duration extrapolation. New preflight/model-integrity/outer-supervisor costs and current resource contention must be accounted separately. Existing off-host backup evidence is NOT VERIFIED. Current CPU/GPU availability, CUDA/BF16 support, versions, storage, access separation and retention capacity belong in the independently measured readiness report.

## Separate future handoff interfaces

Safe preparation may check the existing completion validator against synthetic fixtures and specify read-only ingestion of genuine completed forms with original package bindings, immutable response hashes and human attestations. A future agreement/adjudication stage must preserve both original responses, use opaque image IDs and the frozen rubric, keep assignment/truth/predictions/outcomes hidden, and obtain genuine blinded adjudication where required. It must produce a separately reviewed annotation freeze; this document does not inspect real responses, infer their completion, decide labels, compute agreement or authorize their scientific use.

Future D1 ingestion must bind that annotation freeze, the final-test observation seal and the fixed model registry before any separately authorized prediction stage. Synthetic statistical tests may exercise complete/missing/undefined support and joint source resampling without real labels or effects. D3 interface preparation may bind synthetic one-shot decisions to synthetic once-only continuation descriptors, retaining unknown stopped suffixes and the distinction between projection and executed rollouts. Actual D3 use still requires separately authorized, sealed inputs. Results-section and figure specifications may describe required fields, units, denominators and pending stages; they must contain no fabricated values or inferred scientific conclusions.

## Required author checkpoint

The next decision is whether to approve the exact prospective D2-only sequencing exception and its separately reviewed execution package after readiness and authorization tests pass. **STOP before the first scientific D2 worker until the author explicitly approves that exact scope and the appropriate authority is committed, pushed and independently verified against live private `research/main`.** Approval of preparation or this review alone does not authorize execution or later scientific analysis.
