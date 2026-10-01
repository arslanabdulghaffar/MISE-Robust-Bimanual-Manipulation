# Experiment B: recovered execution prospectively stopped

Status: **PROSPECTIVE STOP; incomplete assigned population; no further execution authorized.**

This is an interruption/accounting report, not a completed five-checkpoint
contrast result. No manuscript, earlier figure, Experiment A, A3 analysis or
previous Phase-5 result was changed. Experiment C was not run.

## FACT: authority, diagnosis and commissioning

The operational recovery amendment was committed and pushed at
`5675afe193e0f5661043caa5c9aa43666b41470c`
(“Amend contrast replication for isolated native workers”), and live private
`research/main` was verified equal before resumption. The amendment SHA256 is
`81cf581479bda21446228c8e56fee23834a75883fd2b15b86c4c823ef9fbec31`.
An independent audit subsequently verified all 229 pre-execution inventory
entries against working bytes and committed Git blobs; the commit contained
230 additions and no changes to previously tracked files.

The [native diagnosis report](vla-five-checkpoint-contrast-native-diagnosis.md)
and its raw artifacts preserve six non-study lifecycle cases. A/B/C/E exited
normally; D/F reproduced SIGSEGV after rendered-environment closure and before
first-model construction returned. Truncated Python import-stack traces were
captured, not a native C/C++ backtrace. The **original native crash's underlying
cause remains unknown**. A failing transition was reproduced, but no individual
dependency, CUDA/OOM mechanism or renderer defect was established as its cause.

Twenty distinct non-study fresh workers completed commissioning: 10/10 under
the preserved initial implementation and 10/10 under the final parent-hardened
implementation. All exited zero, with no native termination. Both independent
commissioning audits passed; all five frozen checkpoints and clean/moderate/
strong plus ungated paths were covered. The final source passed 134 pure or
synthetic tests. These checks did not cover the specific mixed-representation
comparison that subsequently stopped study execution, as detailed below.

## FACT: the sole resumed cell and prospective stop

Only the first original unstarted assignment was attempted:
**seed 12001, model 42, clean**. The policy was initialized before its single
environment, after an exclusive durable claim. The unchanged evaluator returned
through environment closure; result and checksum-bound completion were written.
The independent physical outcome was successful, with 4,122 control steps,
completed steps `[1, 7, 2, 3, 4, 5, 6]`, six accepted authorizations, no gate
rejection, no direct-object-write violation and no evaluator runner exception.

The new result SHA256 is
`a712f171b97e4de56525030a63fc48dcbf3dcd9d3556a2f3089f2bc44c44eb70`.
The original seed-12001 ungated control was neither rerun nor modified; its
SHA256 remains
`7ac537f3ab55a197515ccf18bd39abb9a0ad2ad0055df253755fd6b7b7844d8d`.

The new worker's matched-isolation record reported
`initial_environment_mismatches: [randomization]`. The worker deliberately
returned **2**, not −11; the parent immediately recorded
`PROSPECTIVE_STOP / scientific_integrity_failure` at
`2026-10-01T03:15:54.507043+00:00`. No second recovery-study worker was launched.
This is one retained integrity-stop finding, **not a native crash, technical
missing episode, physical failure, or learned rejection**. Its valid completion
and physical success remain in the accounting, together with its unchanged
failed integrity flag.

### Source-supported metadata diagnosis; no repair or replay

The environment constructor creates each of the four object-offset vectors as
a Python tuple. The frozen evaluator returns those tuples in its in-memory
randomization metadata. The recovery comparison loads its earlier reference
from JSON, which represents those vectors as lists, and directly compares that
reference with the fresh tuple-bearing row. Python dictionary equality treats
equal-number tuples and lists as different. The fresh result is serialized only
after this comparison, converting its tuples to lists too.

Read-only inspection establishes that both saved JSON randomization blocks are
exactly equal. Initial-state, full action and physics hashes, control steps,
completed steps, recovery count, simulation time, physical success, and all
13 controller-render records also match exactly. Applying only the constructor's
tuple types to a copy of the saved candidate metadata reproduces the recorded
comparison failure exactly; comparing the two saved JSON rows passes. This
source-derived metadata check performs no model invocation or simulator replay.
Its reproducible implementation and hash-bound audit are:

- `scripts/audit_vla_contrast_recovery_stop.py`
- `artifacts/research/vla_five_checkpoint_contrast_recovery_v1/stop_metadata_audit.json`

The evidence identifies an **operational cross-process metadata-representation
comparison defect**, not observed numeric randomization drift. It does not
change the frozen comparator, recorded failure flag, original result or binding
stop. No runtime repair, rerun, missing-cell replacement or resumption was made.

The validation gap is explicit: commissioning mode returns empty cross-row
matched-isolation checks, so the 20 workers tested native lifecycle but not a
JSON-loaded reference versus a fresh tuple-valued row. The synthetic fixtures
also omitted this tuple/list round trip. Passing commissioning/tests therefore
did not validate that study-specific boundary.

## FACT: all 480 assigned cells retained

| Assignment group | Assigned | Completed | Observed physical successes | Native missing | Other missing | Unstarted |
|---|---:|---:|---:|---:|---:|---:|
| Shared ungated | 30 | 1 | 1 | 0 | 0 | 29 |
| Five models × three gate conditions | 450 | 1 | 1 | 0 | 0 | 449 |
| Total | **480** | **2** | **2** | **0** | **0** | **478** |

Of the 479 original recovery-eligible cells, **one was attempted and completed**;
478 remain unstarted. There were no replacement seeds, duplicate executions or
claimed-but-incomplete episodes. Among the two observed completions there were
zero physical failures and zero gate rejections. There is separately **one
retained metadata-integrity stop**. A zero `mixed_other` failure-category count
must not be interpreted as zero integrity findings: the stopped row retains
`failure_category: success` and its failed matched-isolation flag.

Each model/condition has **30 assigned cells**. The following are counts,
not available-case success rates or completed 30-episode estimates.

| Frozen model | Clean completed (successes) | Moderate completed (successes) | Strong completed (successes) | Unstarted of 90 assigned |
|---|---:|---:|---:|---:|
| 42 | 1 (1) | 0 (0) | 0 (0) | 89 |
| 123 | 0 (0) | 0 (0) | 0 (0) | 90 |
| 2026 | 0 (0) | 0 (0) | 0 (0) | 90 |
| 3407 | 0 (0) | 0 (0) | 0 (0) | 90 |
| 7777 | 0 (0) | 0 (0) | 0 (0) | 90 |

The new clean cell's observed decisions are retained without filtering:

| Expected phase | Predicted phase | Legal set | Decision |
|---:|---:|---|---|
| 1 | 1 | {1} | Accept |
| 2 | 1 | {1, 2} | Accept |
| 3 | 2 | {2, 3} | Accept |
| 4 | 3 | {3, 4} | Accept |
| 5 | 5 | {4, 5} | Accept |
| 6 | 5 | {5, 6} | Accept |

There is **no first rejected boundary** in the observed new cell. No moderate
or strong study cell was reached. Confidence, actual inference timing, native
gate frames and the complete six-decision journal remain in the raw artifacts.
The six saved frame pairs are only this reached clean stream, not the intended
complete fifteen-stream visualization panel.

## FACT: operational telemetry, reconciliation and inferential withholding

The new worker PID was 532851, parent PID 532640. Parent-recorded worker wall
time was 23.4453 s; evaluator wall time was 15.0077 s. Starting RSS was
18,350,080 bytes, peak RSS 2,550,747,136 bytes and child-end RSS 2,483,793,920
bytes before interpreter exit. The process was reaped and absent afterward.
The CUDA device was an H100 NVL MIG 3g.47gb. Torch allocated memory was 0 before
the policy, peaked at 89,021,952 bytes and was 79,271,936 bytes at child-end,
with the policy still resident. External process-level GPU memory was unavailable
because of permissions. Parent container memory was 7,123,668,992 bytes before
and 7,097,257,984 after; OOM counters did not increase. These are operational
observations, not deployment-performance comparisons or a native-crash diagnosis.

The first frozen reconciliation invocation stopped before any output because
the queue's protocol reference includes an additional `bytes: 29088` field,
whereas the amendment reference contains only path and SHA256. Literal dictionary
equality rejected those matching protocol identities. This second bookkeeping
compatibility gap did not launch an episode or modify evidence. A separate,
strictly post-stop counts-only adapter validates path, SHA and actual byte length
before projecting only that informational reference in memory; its provenance
is recorded explicitly. The frozen queue, amendment, implementation and results
remain unchanged. It cannot authorize execution or complete-population inference.
The separate implementation is
`scripts/reconcile_vla_five_checkpoint_contrast_recovery_stop.py`, with 13 passing
pure/synthetic tests and a retained transcript in
`artifacts/research/vla_five_checkpoint_contrast_recovery_v1/post_stop_reporting_tests.log`.

The complete480 population gate is not met. **All ten within-model paired
contrasts, exact McNemar tests, Holm adjustments, paired-score intervals, Wilson
rates, finite-panel summaries and offline-to-closed-loop joins are withheld.**
No available-case estimator, imputation, replacement or bootstrap was performed.
The existing offline strong-contrast artifact was not reevaluated and is not
joined to this incomplete closed-loop population.

Final canonical artifacts are explicitly marked incomplete/counts-only:
`artifacts/research/vla_five_checkpoint_contrast_study.json`,
`artifacts/research/vla_five_checkpoint_contrast_analysis.json`, and
`artifacts/research/vla_five_checkpoint_contrast_publication_data.json`.
The recovery namespace retains the terminal, claims, completions, telemetry,
prediction journal, native frames, metadata-stop audit and reconciliation audit.
The post-stop reporting adapter records its separate source/hash and the exact
in-memory protocol-reference projection. No recorded scientific value or
integrity flag is rewritten.

## INFERENCE and next authority boundary

W9's five-checkpoint closed-loop contrast requirement remains unresolved by this
recovery attempt. The one clean gated completion cannot establish contrast
robustness, checkpoint heterogeneity, a useful veto, or task-success improvement.
The earlier one-checkpoint strong-contrast failure was **not tested for
replication before this stop**; this is not evidence that it failed to replicate.
The proposed physical-invalidity versus visual-corruption asymmetry cannot be
strengthened from these new observations. Experiment A's complementary negative
monitoring evidence and the earlier Phase-5 result remain exactly as archived.

Any future continuation requires a new author decision addressing the
serialization/comparison boundary and its missing commissioning coverage while
preserving both completed study cells. This report grants no repair, replay,
replacement, new experiment or manuscript-revision authority. **STOP for author
review.**
