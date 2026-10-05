# Experiment D Stage 1: source 14128 accounting-only recovery

Status: **PASS_AUTHORIZED_ACCOUNTING_ADOPTION_NO_NEW_SCIENCE**.

Baseline: `3e522d1776f44d0db7b421742bc0c0a678b735e0`.
This report records the narrowly approved adoption of existing validation-source
evidence. It does not authorize scientific continuation.

## Verified incident and interpretation

The original ledger contains 383 numeric events. Event 382 is the sole
`D1_VALIDATION_COLLECTION / source_14128` CLAIM; event 383 records outer PID
993283. No ordinary outer TERMINAL, candidate terminal, or outer `parent_exit.json`
was durably published. The original claim and START remain unchanged.

The existing inner collection claim, worker start, completion, result binding,
and inner parent exit were verified. The frozen source is validation/scientific,
uses the exact Stage 1 authority SHA and 7,500-step budget, and records zero model
inference calls. All four B3/B5 × sham/disturbance slots are GENERATED and have
their existing branch, snapshot, and native-image provenance. Six existing RGB
files pass native-size, file-hash, and applicable decoded/resized-hash checks.
Snapshots were hashed, not deserialized or replayed. Saved physical labels were
checked for transcription consistency, not recomputed or analyzed.

The frozen completion records environment closure before publication; the inner
parent records verified completion, a reaped worker, and exit code 0. Outer PID
993283 and inner worker PID 993366 were absent at verification, adoption, and the
post-adoption audit, with no source-owned worker found. PID absence means only
`CURRENTLY_NOT_RUNNING`; it does not establish historical exit or reap status.

The original outer exit code and wall time remain null, and its exit/reap status
remain `UNKNOWN_NOT_DURABLY_RECORDED`. No outer exit, reap event, wall time, normal
terminal, or scientific technical-missing record was fabricated. The verified
saved execution evidence indicates no unauthorized state rewrite; this is not a
claim of a new physical replay test.

## Accounting mechanism and compatibility boundary

The sole adoption is an exclusive, durably published overlay at
`artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger/recovery_14128_v1/adoption.json`.
It binds the exact event-383 hash, original CLAIM/START, immutable amendment,
passing verifier report, and inner lifecycle descriptors. It does not rewrite
or insert an ordinary historical ledger event.

The recovery-aware reader preserves three separate concepts:

| Concept | Source 14128 classification |
| --- | --- |
| Existing scientific collection evidence | GENERATED |
| Assignment accounting | SATISFIED_BY_AUTHORIZED_ACCOUNTING_RECOVERY |
| Original outer lifecycle | UNKNOWN |

The visible lifecycle status is
`RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN`, not ordinary GENERATED terminal
accounting. A second adoption, retry, replacement, other seed, training fit,
missing START, existing normal terminal, live worker, altered payload, incomplete
inner lifecycle, incomplete slot population, inference call, duplicate output,
or integrity-failure evidence is rejected.

`src/mise/reviewer_round2_d_stage1_accounting_recovery.py` exposes versioned
`load_state`, `append_event`, `validate_stage_order`, and `terminal_population`
interfaces. The private compatibility module is built only from the exact
hash-checked frozen V1 ledger source: four ordering-predicate calls are routed to
the recovery-aware predicate, with reverse-AST equality checked. Original module
globals are untouched; normal terminal verification and event application
retain their original syntax and strict actual-exit/reap requirements. Any
prospective normal ledger event must additionally bind the adoption SHA.

These are accounting compatibility interfaces, not a scientific dispatcher.
The original V1 coordinator and runtime authority remain unchanged and
intentionally still see their original active 14128 claim. An authorized future
resumption must explicitly route its runtime and barriers through the versioned
recovery-aware path; invoking the old scientific CLI is not a supported resume
path. No such scientific integration or continuation was executed here.

The new command
`scripts/recover_reviewer_round2_d_stage1_accounting_v1.py` exposes only `verify`,
`adopt`, and `status`. Verification and adoption are write-once operations and
have already completed; they must not be rerun to overwrite their records.
Read-only `--stage status` reconstructs the recovered accounting state. It returns
`execution_permit: false` and requires separate author resumption.

## Preservation and tests

The pre-metadata audit inventoried every source-14128 file. All 20 original files,
totalling 446,570,315 bytes, have identical SHA256 values before and after recovery.
All 894 original ledger/assignment files, including all 383 numeric events, are
unchanged. The adoption overlay is the only new file inside the ledger tree.
The original 217 frozen source bindings, 13 asset bindings, 18 Stage 1 adapter
bindings, authority, review protocol, source freeze, and pre-existing tracked
files all remain unchanged. The source population is still exactly 14001–14128.

All **635 pure/regression tests in 25 suites passed**: 508 unchanged prior tests
and 127 new recovery tests. The report binds the exact eight new implementation,
supervisor, and test files before and after the run. Tests used temporary
synthetic metadata/pixels, not scientific model execution or new environments.
Normal lifecycle rejection, distinct recovered counts, immutable source bytes,
single-use recovery, and all 19 author-specified negative cases are covered.

## Final accounting and stop boundary

| Population / state | Verified accounting |
| --- | --- |
| TRAIN | 100/100 ordinary terminal assignments |
| VALIDATION | 28/30 accounted: 27 ordinary + 1 recovered (14128) |
| VALIDATION unattempted | 14129, 14130 |
| Active assignment, recovery-aware reader | None |
| Original outer lifecycle unknown | One (14128) |
| Training fits / final-test sources attempted | 0 / 0 |

New scientific MuJoCo executions, 14128 reruns, 14129/14130 attempts, model fits,
scientific inference calls, scientific outcome analyses, replacement outputs,
regenerated scientific bytes, seals, and manuscript changes are all zero.
Model, manifest/seal, and annotation namespaces remain absent. All five generic
scientific authorization flags in the recovery amendment are false.

**STOP for author review before validation 14129–14130.**

## Committed recovery provenance

- [Author approval](reviewer-round2-experiment-d-stage1-accounting-recovery-approval-v1.txt).
  This readable archive normalizes line endings. The original attachment's exact
  text, byte length, and SHA256 are preserved in the pre-recovery audit JSON.
- [Before audit / exhaustive hash inventories](../../artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_before_v1.json).
- [Passing pure-test report](../../artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_tests_v1.json).
- [Recovery amendment](../../eval/research/reviewer_round2_experiment_d_stage1_accounting_recovery_v1.yaml).
  SHA256: `343ef9900bf6e7c7ab5387b8c728b23673401bfdd40b8d771732a013cd608b9c`.
- [Real-evidence verification](../../artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_verification_v1.json).
- [Adoption overlay](../../artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger/recovery_14128_v1/adoption.json).
  SHA256: `950445ec0d5d96b8140a29a980efd649de960e77974ef540d943c9d3df81edbe`.
- [Post-adoption audit](../../artifacts/research/reviewer_round2_experiment_d_stage1_accounting_recovery_post_audit_v1.json).

The two original claim/START anchors and the small original source-14128 claim,
start, completion, parent-exit, records, and four branch-record JSON files are
archived unchanged as required provenance bindings. Large snapshots, native RGB,
and the source trajectory remain in their canonical local namespace and are
bound by the exhaustive committed hashes. Other pre-existing Stage 1 ledger and
scientific payloads are not wholesale archived in this narrow recovery commit.
Full replay verification therefore requires the preserved local files; a fresh
Git clone alone is not claimed to contain the complete Stage 1 dataset.
