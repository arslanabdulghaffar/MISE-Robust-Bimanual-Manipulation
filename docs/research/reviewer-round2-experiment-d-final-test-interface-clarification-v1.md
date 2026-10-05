# Experiment D Stage 1: final-test interface clarification v1

Status: **FINAL_TEST_INTERFACE_READY_FOR_EXECUTION_REVIEW**.

This is an implementation, pure-test and read-only-preflight package. It is not
final-test collection, completed annotation, final scientific provenance, or an
execution permit. Source **14131 must not start under this package**. All 50
assigned final-test sources, 14131–14180, remain unattempted.

## Authority and preserved baseline

The author clarification is archived verbatim, including its original UTF-8
line endings, in
`artifacts/research/reviewer_round2_experiment_d_final_test_interface_author_approval_v1.json`.
The companion readable author-approval text uses LF line endings. The archive
records the original attachment SHA256 and the readable-copy SHA256 separately.

Accepted baseline: `b5bc971bf0b215c5afb42f61fa320852b8327cd4`,
“Archive Experiment D model registry remote freeze”. The earlier no-change
preflight is preserved in
`artifacts/research/reviewer_round2_experiment_d_final_test_previous_readonly_findings_v1.json`.
Its observation timestamp was not durably recorded and is not reconstructed.
It is a historical finding, not evidence that the new replay ran in that turn.

Unchanged scientific bindings:

| Binding | Frozen value |
| --- | --- |
| Stage 1 authority SHA256 | `f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420` |
| Review protocol SHA256 | `71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2` |
| Registry SHA256 | `8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d` |
| Registry-freeze commit | `513c946e8aabda016f99e4cb15409160dc79d2ac` |
| Recovery-aware registry barrier | Event 472 |
| Event 472 SHA256 | `25f5ed1adc11f1ed79adbdff9562bdde8bd4b8f9dd6b21c29776e0f1f5eaaf66` |

No historical source, protocol, ledger event, training validator, checkpoint,
result, paper, or rubric is edited. No missing historical record is replaced.
Source 14128 remains `RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN`;
its original outer exit/reap statuses remain
`UNKNOWN_NOT_DURABLY_RECORDED`, not a fabricated normal termination.

## Additive files and current authorization

The new review manifest is
`eval/research/reviewer_round2_experiment_d_final_test_interface_v1.yaml`.
It binds every new implementation, CLI and test by SHA256, the exact approval,
the preserved prior finding, and the final pure-test report. Its review status
is not a change to the frozen scientific protocol or its historical flags.

All current-turn permissions are false:

```yaml
execution_authorized: false
training_authorized: false
study_collection_authorized: false
final_test_collection_authorized: false
model_inference_authorized: false
scientific_analysis_authorized: false
annotation_export_authorized: false
```

`src/mise/reviewer_round2_d_stage1_final_test_runtime.py` denies scientific
dispatch before any file, worker or model access. Changing a YAML flag cannot
activate this implementation-review version. A separately reviewed author
resumption must establish execution authority and operational dispatch before
collection. Direct replay-ledger appends and export/proof publication also pass
through this denial. Pure state validation is not permission to execute.

The review access guard denies model/simulator imports, scientific checkpoint
payload opens, and writes to protected study-data/model/ledger namespaces.
Explicit synthetic fixtures reside in external temporary directories. No
scientific checkpoint or image is substituted into a synthetic fixture.

## 1. Null-response annotation v2

Implementation: `src/mise/reviewer_round2_d_stage1_annotations_v2.py`.
CLI: `scripts/export_reviewer_round2_d_stage1_annotations_v2.py`.

The historical file `src/mise/reviewer_round2_d_stage1_annotations.py` is
byte-identical; its SHA256 remains
`b7541faf5786fc2052b31b1c1e8b01328f7cc4059868ec39d6e3c902b60051ba`.
The frozen publisher code object is reused with a private globals copy whose
only changed publisher binding is the template constructor. Historical module
globals are not monkey-patched. The scientific rubric is reused unchanged.

The response schema is `mise.D.stage1.blind-annotation-response.v2`:

```yaml
annotation_status: UNANSWERED_TEMPLATE
rater_id: null
independent_blinded: false
records:
  - opaque_id: "<opaque identifier from the package>"
    category: null
    cue: null
    target_visibility: null
    rationale: null
```

All four response fields must be null, including rationale. Null means **no
human response exists**. `OBSERVABILITY_UNDETERMINED` is a completed human
judgment, and `uncertain` is a completed cue/visibility judgment; none is an
unanswered placeholder. `rater_kind: HUMAN` identifies the intended response
type, not an actual annotator. No identity or independence is asserted.

Future `COMPLETED` validation requires a nonempty rater identity matching an
independently confirmed identity supplied by the caller, an independent-blinded
attestation, every assigned opaque ID exactly once, frozen category/cue/visibility
choices, and a nonempty rationale. The validator does not authenticate a person,
adjudicate responses, or infer scientific eligibility. Staffing remains
`OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED`.

The public image package retains only opaque ID, native RGB and boundary
definition, with the unchanged rubric and unanswered form. Seed, source,
assignment, validity, model, authorization and outcome identities remain private.
Private directory/file permissions remain 0700/0600. The exporter reads exactly
the three bound observation documents and their native PNGs; it does not read or
hash the separate outcome seal. Synthetic tests poison forbidden outcome paths,
check native RGB integrity, and test permissions and public/private isolation.
No scientific package or human annotation is created in this turn.

## 2. Checkpoint-free historical replay

Implementation: `src/mise/reviewer_round2_d_stage1_final_test_replay.py`.

The adapter validates the accepted 472-event prefix against committed baseline
bytes, recovery metadata, the 25 complete fits, five original references and
retention inventory. Selected path/SHA256/size and selected-epoch descriptors
must agree across registry, completion, inventory and remote-freeze metadata.
The registry and event 472 must also match their current-HEAD committed bytes;
live private `research/main` must equal that HEAD and descend from the accepted
baseline and registry-freeze commit. File existence alone is not sufficient.

Git metadata paths are admitted before requesting objects. Checkpoint paths are
checked only as descriptors: payloads are not opened, hashed, deserialized or
stat-tested. The committed recovery adoption also authenticates the descriptor
of source 14128's intentionally local-only trace. The adapter does not read that
raw trace to replay its accepted accounting status.

This proves the already frozen scientific identity/provenance chain. It does
**not** assert a fresh verification of local checkpoint tensor bytes. Original
training/registry-publication payload validators remain unchanged and stronger
payload verification remains required in their original scopes.

The frozen lifecycle code runs in an isolated namespace with only its historical
registry-file reader rerouted to committed descriptors. Future final-test suffix
events retain strict ordinary terminal checks, exact assigned seeds, ascending
one-source-at-a-time order, no replacements, failure STOP, and the existing
observation/outcome acceptance-receipt boundary. Environment-close-before-
publication is not changed. Only collection, its embedded continuation, DATA_SEAL,
BLIND_ANNOTATION_EXPORT and final sidecar PROVENANCE_VERIFY are admitted. Training,
registry creation, model inference, D2, effects and unknown usage fail closed.

## 3. Final post-export provenance sidecar

Implementation: `src/mise/reviewer_round2_d_stage1_final_provenance.py`.
CLI: `scripts/verify_reviewer_round2_d_stage1_final_provenance.py`.

This is a verifier for a **future completed** corpus, not evidence of one now.
`verify_final_state(publish=False)` first checks the historical replay and final
completeness barrier. The present state must be rejected before opening any
future scientific data. Optional proof publication requires separate authority.
It never changes event 472 or introduces another canonical REMOTE event.

Future canonical inputs/output:

- Accounting input:
  `artifacts/research/reviewer_round2_experiment_d_stage1_final_test_accounting_v1.json`,
  schema `mise.D.stage1.final-test-accounting.v1`.
- Proof output:
  `artifacts/research/reviewer_round2_experiment_d_stage1_final_provenance_v1.json`,
  schema `mise.D.stage1.final-provenance.v1`.

Neither artifact is created in this turn. The accounting input must report PASS,
the exact 50 seeds, 50 ordinary terminals, zero recovered/missing/failed/unattempted
final sources, no active assignment, generated-branch and matching continuation
counts, zero duplicate/gate/inference counters, zero forbidden-work counters and
no effect analysis. The verifier independently compares those values to the
bound raw metadata; accounting declarations alone do not prove completeness.

| Author check | Verification obligation |
| --- | --- |
| A | Exact authority/review/source/assets; current live private HEAD and committed bytes |
| B | Accepted train/validation seal, 14128 recovery, 25 fits, registry and event 472 |
| C | Exactly 14131–14180, 200 assigned branch slots, no extra/replacement source, normal inner/outer terminals |
| D | Exactly one continuation for each generated branch; none for unreached branches; frozen schedule-only authorization |
| E | Bound observation manifest/audits; population and cross-split identity checks; no outcome fields |
| F | Physically separate outcome seal, complete raw outcome/trace correspondence and integrity; no effect estimation |
| G | Observation-only export, opaque/native RGB matching, null templates, no claimed annotators, private permissions |
| H | Forbidden-stage/artifact/ledger checks, unchanged paper, zero inference declarations and unchanged schedule-only source |

Zero-work verification is a combination of frozen structural controls, canonical
artifact/ledger absence checks and source/accounting declarations. It is not
represented as independently measured telemetry for every possible process.
Future raw outcome reads check correspondence, hashes and arithmetic accounting,
not task-success effects, subgroup results or scientific comparisons.

Private-map contents remain local and restricted. Only their path/hash/size
descriptor is included in committed provenance. The map itself must not be staged,
printed or copied into the public package. Observation/outcome seal metadata,
ledger events, accounting and export/public-metadata descriptors form the future
remote provenance chain. Native images and raw local data remain bound through
descriptors; public scientific identity is never recovered from the private map
in a report.

## Tests, preflight and publication

The machine-readable test report is
`artifacts/research/reviewer_round2_experiment_d_final_test_interface_tests_v1.json`.
It records exact source hashes, actual per-suite/total counts and subprocess
outputs. All new interface tests are mandatory, including each author-requested
negative case. The runner uses 22 explicit interface/lifecycle/metadata suites,
not the entire historical training or scientific test suite.

Final scoped result: **779 tests PASS**: 188 tests across the five new suites and
591 applicable historical regression tests. The new-suite counts are annotation
37, checkpoint-free replay 36, final provenance 53, review-only runtime 28 and
read-only preflight 34. These counts exclude the four disclosed incompatible
historical tests below; they are not counted as passing or silently skipped.

Four individually named historical tests are excluded from this phase's passing
regression scope. Two recovered-runtime tests assume the pre-training model
namespace is absent; two training-preflight tests import a now-forbidden model
module. Their unmodified probe (97 tests: 93 pass, one failure, three errors) is
preserved in
`artifacts/research/reviewer_round2_experiment_d_final_test_legacy_test_probe_v1.json`.
These are disclosed phase incompatibilities, not silently converted passes. No
new interface test is excluded; frozen tests and guards are not weakened.

The fresh read-only report is
`artifacts/research/reviewer_round2_experiment_d_final_test_interface_preflight_v1.json`.
It verifies the live repository/barrier, original source/assets/packages, 25+5
descriptors, 130 existing train/validation sources, absence of final-test data,
all 50 unattempted seeds, no stale worker, available disk/memory, and the three
new interfaces. Disk must meet the existing 245,000,000,000-byte retention
threshold. Memory headroom is reported; no new scientific memory threshold is
invented. Off-host backup remains unverified; no cleanup is authorized.

Code and metadata are committed with exact paths and pushed only to private
`research/main`. A post-push read-only verification checks the committed manifest
and exact live remote HEAD. This review package does not self-certify collection
completion or permit source 14131. Stop for the author's next instruction.
