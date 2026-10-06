# Experiment D Stage 1 final-test completion v1

Date: 2026-10-06 UTC. Status: `PASS_FINAL_STAGE1_PROVENANCE`.

This is collection, lifecycle, integrity and archival accounting only. It is not
a model evaluation, task-success aggregate, effect/utility analysis, D2 study,
human annotation result or manuscript claim upgrade.

## Authority and publication chain

The author-reviewed baseline was
`593dc67f4bfc9893e00d8365fd1bb06c6698f79f`.
Only final-test collection, embedded schedule-only continuation, data sealing,
blind annotation export and final provenance verification were authorized.

| Publication boundary | Commit | Verification |
| --- | --- | --- |
| Activation, before source 14131 | `7b2e19fd96ed872be5139cb0b8e705bb435f3daa` | Live private `research/main` and exact activation bytes verified before collection |
| Completed corpus, seals, accounting, retention | `621e4915c1d066c5cbbc695c6b79ef66bddeede8` | All 616 added metadata files matched committed bytes; live remote HEAD verified |
| Blinded export metadata | `cb38a573821fd1988044d7e7f46b759797706a2a` | All 15 added metadata files matched committed bytes; live remote HEAD verified |
| Proof and this completion report | Subsequent archival commit | Its SHA and post-push live/exact-byte verification are reported in the final handoff, avoiding a self-referential commit identifier |

The proof independently verified 640 bound metadata files at export commit
`cb38a573821fd1988044d7e7f46b759797706a2a`. That is intentionally its verification
HEAD, not the later commit containing the proof itself. Publication is an
additive sidecar; the ledger remains at event 628, with no new REMOTE event.
The immutable accounting snapshot records event 625 because it preceded export.

Original authority, review protocol, reviewed final-test interface, reviewed
annotation/replay/verifier sources and frozen scientific implementations remain
unchanged. The separate execution authority has SHA256
`eb35543c77b3ac709110ceea1c7843b0d3af2b424f2ed4490b79ff97ee6a777c`.
Its only true permissions remain:

- `final_test_collection_authorized`
- `final_test_schedule_continuation_authorized`
- `data_seal_authorized`
- `blind_annotation_export_authorized`
- `final_provenance_verify_authorized`

All historical generic permissions and later-stage permissions remain false.
The reviewed manifest's disabled flags were not flipped. The activation's pure
test report records 908 passing tests across 25 suites, retaining the four
documented historical phase exclusions. Fresh post-activation preflight passed
before source 14131; collection did not start from an unpublished authority.

## Registry and historical state

Registry: `artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json`.
Unchanged SHA256:
`8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d`.

The 25 completed fit descriptors and five original references remain unchanged;
checkpoint payloads were not opened or deserialized for these checks. The
registry freeze remains `513c946e8aabda016f99e4cb15409160dc79d2ac` at event 472.
Event 472 is unchanged, SHA256
`25f5ed1adc11f1ed79adbdff9562bdde8bd4b8f9dd6b21c29776e0f1f5eaaf66`.

The accepted train/validation seal remains valid. Historical validation source
14128 remains `RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN`, with outer exit and
reap `UNKNOWN_NOT_DURABLY_RECORDED`. No historical missing record was replaced,
and that source-specific amendment was not applied to any final-test source.

During this final-test stage: checkpoint payload opens = 0; model
initializations = 0; scientific model inference calls = 0.

## Final-test lifecycle accounting

Exactly seeds 14131–14180 were assigned, ascending and one at a time. Capacity
14181–14200 remains unused. No retry, replacement, expanded population,
standalone continuation or adaptive source selection occurred.

| Accounting item | Count/status |
| --- | --- |
| Assigned sources | 50 |
| Ordinary terminals | 50 |
| Recovered final-test terminals | 0 |
| Technical missing | 0 |
| Integrity failures | 0 |
| Unattempted | 0 |
| Active assignment | None |

Every source has verified ordinary inner and outer exit 0/reap, completion,
result bindings and environment-close evidence. All 200 branch slots were
GENERATED. The 50 source assignments occupy events 473–622; DATA_SEAL occupies
623–625; BLIND_ANNOTATION_EXPORT occupies 626–628. Both final operations exited 0
and were reaped. No task-owned collection worker remained after completion.

| Boundary accounting | B3 | B5 |
| --- | ---: | ---: |
| Reached sources | 50 | 50 |
| Sham GENERATED | 50 | 50 |
| Disturbance GENERATED | 50 | 50 |
| BOUNDARY_UNREACHED slots | 0 | 0 |
| VALID | 50 | 48 |
| INVALID | 50 | 52 |
| INDETERMINATE | 0 | 0 |

Validity denominators are **100 GENERATED branches per boundary**, not 50
sources. These are initial independent physical-prerequisite labels; neither
assignment nor eventual task success defines them. No eventual-success
aggregate or scientific effect was computed.

The frozen interventions were preserved: B3 zero-force sham for 45 ticks versus
−1 N for 30 ticks followed by 15 zero-force settling ticks; B5 disturbance sets
action index 11 to the absolute +0.22-rad target for all 15 ticks, while sham
retains the saved actuator vector for 15 ticks. No timer/budget reset or hidden
state correction was introduced.

Generated branches = 200; embedded schedule-only continuation records = 200;
duplicates = 0; learned-gate calls = 0. Raw continuation outcomes were retained
without model predictions, utility estimates or task-success aggregation.

Accounting artifact:
`artifacts/research/reviewer_round2_experiment_d_stage1_final_test_accounting_v1.json`.
SHA256: `c232b10d11a41249b3b43388f1b597f2597f70eb11843c90966206e963e718fa`.

## Separate seals and leakage checks

Observation/model-input seal:
`data/reviewer_round2_experiment_d_v1/manifests/final_test/records.json`.
SHA256: `40cedffbb542043aadc4f19a6df69a386d4dca6e316794ce3f847abe0c6e1d08`.
It contains 200 generated branch records and 200 native-image bindings.
Leakage/population checks passed: exact assigned seeds, no capacity source,
train/validation overlap or cross-source/cross-split identity collision.
No continuation outcome or computed authorization decision is present.
The frozen `monitor_decision: RESERVED_FOR_LATER_AUTHORIZED_INFERENCE` field is
only an uncomputed sentinel, not a model decision.

Stage 1 audit:
`data/reviewer_round2_experiment_d_v1/manifests/final_test/stage1_audit.json`.
SHA256: `b61f0fc88760ad0a92b564c31b0a3964c4c13eb68ab466bc897b194788cb7307`.
Status: `PASS`.

Separate outcome seal:
`data/reviewer_round2_experiment_d_v1/manifests/final_test/continuation_outcome_seal.json`.
SHA256: `b49ef4fa3b59bbf7047ca8e4ccfaa01afce0fe453d556c32faa17d9aafabc973`.
Status: `PASS`; 200 continuation identity/descriptor records bind their raw
outcomes and traces. Observation/outcome separation passed. The final verifier
read outcome identities/integrity fields without calculating scientific effects;
that permitted proof step is distinct from the outcome-denied annotation export.

## Blinded annotation package

Public directories:

- `data/reviewer_round2_experiment_d_v1/annotations/public/annotator_1/`
- `data/reviewer_round2_experiment_d_v1/annotations/public/annotator_2/`

Each contains 200 native PNG copies and manifest/template/rubric JSON files.
There are 200 distinct blinded observations, 400 image copies, two template
files and 400 unanswered rows across the two packages; 406 public files total.
All public hashes/sizes and exact directory whitelists passed independent audit.

Both templates retain `UNANSWERED_TEMPLATE`, null `rater_id` and false
`independent_blinded`. Every category, cue, target-visibility and rationale
response is null. The scientific rubric is unchanged. No human identity,
completed response, AI annotation, agreement statistic or adjudication was
invented. Staffing remains `OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED`.

The frozen exporter has one provenance record, not a separate public-provenance
file: `data/reviewer_round2_experiment_d_v1/annotations/private/export_provenance.json`.
Its SHA256 is
`cbe14df641482bd7108630060fefbd314938b2f6d3057c3c71e4615d12ad0df5`;
it hash-binds both public packages and the private-map descriptor. It is
committed metadata, while the mapping contents remain local and uncommitted.

Private-map **descriptor only**: 147,786 bytes, SHA256
`50af79e2b0757365824775eb73607067a5b4b42853e65eef83946c252639bd99`.
No mapping contents are included here or disclosed in the public packages.
Private directory permissions are 0700; private files are 0600. Isolation passed.
The reviewed proof checked mapping consistency privately without publishing it.

Exporter outcome-seal reads = 0; outcome-seal hashes = 0;
`continuation_outcomes_consumed: false`. The export runtime denies outcome-seal
and raw-outcome access; export provenance explicitly records no such read/hash.

## Final proof and verification scope

Proof: `artifacts/research/reviewer_round2_experiment_d_stage1_final_provenance_v1.json`.
SHA256: `5ca07b1e38e356106c5e23d546ab7d3f28725ddb5fdeedb5d761c5c891636235`.
Status: `PASS_FINAL_STAGE1_PROVENANCE`; all checks A–H pass.
The proof rehashed retained scientific payloads, checked lifecycle/population,
once-only continuation correspondence, unchanged history/registry, seal
isolation, null templates, restricted mapping and forbidden-work absence.
It verified 640 remotely committed metadata bindings and 400 raw outcome/trace
bindings. It did not open checkpoint payloads or run a model.

Zero-call and forbidden-work assertions reflect the frozen schedule-only code,
runtime guards, source declarations, canonical artifact/ledger checks and paper
Git diff; they are not independent operating-system process telemetry.

Final-test model inference, contrast inference, D2 scientific episodes, D1/D2
effect analyses, D3 projections and manuscript revisions are all zero. No new
scientific training, Experiment C or second-task execution ran. The authorized
physical-state collection and its schedule-only continuations did run; this is
not a claim that no simulation occurred.

## Resources and retention

| Resource | Bytes/status |
| --- | --- |
| Starting free disk, completed preflight immediately before collection | 308,982,463,856,640 |
| Ending free disk, after proof, 2026-10-06 11:55:53 UTC | 308,792,981,979,136 |
| Retained new final-test source files | 22,905,152,470 across 1,400 files |
| Of those: snapshots | 22,208,006,652 |
| Of those: raw continuation outcomes/traces | 576,645,747 |
| Additional annotation tree | 14,849,055 across 408 files |
| Independently verified off-host backup | `OFFHOST_BACKUP_NOT_VERIFIED` |

The starting value is the preflight's ending measurement, not its earlier
startup sample. Free space is shared-filesystem availability; its change is not
an estimate of study storage consumption or a quota guarantee. The ending value
is measured after scientific/export/proof work and before final Git archival.
The retained-source total excludes annotation copies and outer-ledger metadata.
The annotation-tree total includes 406 public files and two private files,
counted by file sizes without disclosing mapping contents.

Retention inventory:
`artifacts/research/reviewer_round2_experiment_d_stage1_final_test_retention_inventory_v1.json`.
SHA256: `ed1a63fb15239b71dc719d82f8b40c6117d088213fa98f288d770fb964a72fa8`.
Large raw payloads remain local with committed hash/size provenance. No source
payload, snapshot, native image or raw outcome was deleted or regenerated.

## Stop boundary

After exact-path archival and final live remote/committed-byte verification,
stop for author review. No model inference, effect analysis, annotation work,
D2/contrast/D3 execution, manuscript update, Experiment C or second task follows
from this completion.
