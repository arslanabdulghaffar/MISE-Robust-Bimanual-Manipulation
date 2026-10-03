# Experiment B — second interruption archive and draft recovery V3

Status: **INTERRUPTED; NOT COMPLETE. STOP for author review.**

This is an archival, counts-only record under the
[author's approval](experiment-b-interruption-2-author-approval.txt), not a
scientific result or execution authorization. The approval text is preserved
with CRLF line endings normalized to LF. No study cell, diagnostic simulation,
Experiment C, final scientific analysis, or manuscript revision was performed
in this archival task.

## FACT: assigned population and immutable observations

| State | Cells | Meaning |
| --- | ---: | --- |
| COMPLETE | 208 | Two previously preserved results and 206 new V2 completions |
| CLAIMED_INCOMPLETE | 1 | `seed_12014_ungated`; scientific endpoint unavailable |
| UNSTARTED | 271 | Exact original ordered suffix beginning `seed_12014_model_42_clean` |
| Total assigned | 480 | Original population, not a redefined available-case population |

The completed cells are exactly original assignment indices 0–207. The orphan
is index 208. The untouched queue is exactly indices 209–479, ending at
`seed_12030_model_7777_strong`. No cell is omitted, duplicated, rerun, replaced,
redrawn, or reordered. Completion counts are not physical-success counts.

All 206 newly recorded V2 worker exits have return code 0, valid completions,
recorded process cleanup, and passing saved parent validation. The original
retained ungated control has a different, legacy execution schema: its old
seed-level worker exit records −11 **after durable completion**. That old
event is not a new V2 native termination and does not establish the cause of this
orphan.
Its ungated prediction journal is inapplicable under the original schema;
none has been fabricated. The retained V1 model42-clean result has its real
journal and exit record. Both retained result hashes and the historical
`shared_ungated.passed: false` flag remain unchanged.

## FACT: execution chronology and unresolved cause

The following are timestamps saved during the V2 segment, not reconstructed
termination times. Human-readable local times are Asia/Seoul (UTC+09:00).

| Recorded event | Source timestamp (UTC) | Asia/Seoul |
| --- | --- | --- |
| First V2 study launch | `2026-10-01T05:32:02.519865+00:00` | Oct 1, 14:32:02.519865 |
| Last recorded clean exit | `2026-10-01T07:18:32.364910+00:00` | Oct 1, 16:18:32.364910 |
| Orphan launch | `2026-10-01T07:18:32.749849+00:00` | Oct 1, 16:18:32.749849 |
| Orphan child READY | `2026-10-01T07:18:32.864204+00:00` | Oct 1, 16:18:32.864204 |
| Last saved claim | `2026-10-01T07:18:32.869238+00:00` | Oct 1, 16:18:32.869238 |
| Actual segment termination/end | **UNKNOWN** (`null` in archive) | **UNKNOWN** |

The orphan preserves launch, READY, durable claim, and a zero-byte log. READY
contains partial child-start telemetry. Its separate child-telemetry, result,
completion, prediction, worker-exit, missingness, and parent-validation records
are absent. The claim records parent PID 547642 and child PID 636168; neither
was present at archival inspection. PID absence at inspection does not establish
when, why, or how either process terminated. No recorded evidence establishes
external shell/session loss, scheduler termination, or an OS/container event.

**ROOT CAUSE UNRESOLVED.** Termination cause is `unknown`. In particular, the
absence of an exit record does not establish SIGSEGV, OOM, CUDA failure, physical
failure, or a gate rejection. No missing telemetry or terminal event has been
fabricated. The last claim timestamp is not substituted for the unknown end
timestamp. The frozen V2 orphan/exceptional guard prevents automatic resumption.

## FACT: provenance and archival integrity

Before archival writes, local HEAD and live private `research/main` both were
`b3c070a8c31e52455bab77a18ca3ad83473af8cb` ("Correct contrast recovery metadata
comparisons prospectively"). The worktree had no tracked changes; six unrelated
untracked paths were excluded from this task and were not opened, hashed, or
staged. The new archive commit is a descendant of that execution commit; the
execution authority recorded in historical claims is not rewritten.

The original scientific protocol remains
`eval/research/vla_five_checkpoint_contrast_protocol_final.yaml`, SHA256
`f4e3d996d1e1ff29682885ec3d74204e630650b3e9a02ca6c0fdc6ad44958af2`.
The executed V2 amendment remains
`eval/research/vla_five_checkpoint_contrast_recovery_amendment_v2.yaml`, SHA256
`352d216effc42cc33ddeecd5a6e7065a382dc5c0f90906d7d4fcba0515bca121`.
V1, the earlier interruption/stop records, commissioning evidence, and all
previous scientific results remain immutable.

The new machine-readable records are:

- [Initial repository observation](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2_initial_state.json): pre-write local/remote HEAD, Git-status output, and exact partition; the unrecorded precise observation time is left null.
- [Interruption record](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2.json): all 480 original IDs and their three-state partition; unknown orphan cause; no execution authorization.
- [Completed-cell manifest](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2_completed_manifest.json): all 208 identities, checkpoint/condition assignments, result hashes, and applicable original provenance records. SHA256: `ef9e348a839c7396962772e0de6d3d2e9ab7c92404fc5d05aac9c7d20b47578d`.
- [Untouched queue](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2_unstarted_queue.json): exactly 271 original assignments in order, excluding every completion and the orphan. SHA256: `a3f263793c33495771b073786cab810bfcfb9180695201c86e9277d3fc6ec89e`.
- [Evidence inventory](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2_evidence_inventory.json): byte/hash references for the unmodified V2 execution namespace, including all partial orphan files and native visual evidence.
- [Independent integrity audit](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2_integrity_audit.json): read-only source/checkpoint, assignment, provenance, and preservation checks.
- [Archival verification](../../artifacts/research/vla_five_checkpoint_contrast_interruption_2_archive_verification.json): 24 passing pure regression tests, generator/test source bindings, and the counts-only archive-generation record; no simulator or model execution.

Orphan claim: `artifacts/research/vla_five_checkpoint_contrast_recovery_v2/claims/seed_12014_ungated.json`,
SHA256 `fccdf9174c2fa88e8487934d7cf3a8e4240a9ea7b43223fae344e5436004a23a`. Its absence of completion and exit records
is explicitly retained, not repaired by synthesizing those records.

Integrity verification covers unique identities and the original assignment
order; all recorded result/claim/completion/journal hashes; protocol identity;
checkpoint bindings; unchanged frozen source, scene, and asset hashes; saved
parent checks; the original historical false flag; and absence of execution
artifacts for every untouched cell. Original condition definitions and contrast
factors remain unchanged. Archiving preserves generated bytes in place. The
empty operational lock is inventoried but excluded from Git staging; it is not
a scientific result or an execution/completion record.

This archive does not call the frozen final reconciler: that loader requires
a real terminal record and complete worker-exit provenance, which this interrupted
segment lacks. The archive is not a final-loader PASS. No final V2 analysis,
publication-data, analysis-view, or reconciled-study artifact was generated;
older, already committed counts-only artifacts remain unchanged.

## Author-review-only recovery proposal

[Recovery amendment V3](../../eval/research/vla_five_checkpoint_contrast_recovery_amendment_v3.yaml)
is **DRAFT_NOT_EXECUTION_READY**, with **execution_authorized: false**.
It binds the completed manifest, orphan evidence, untouched queue, previous
amendments, and unchanged scientific/operational requirements. No V3 execution
implementation has been introduced, and no V2 guard has been bypassed.

The 208 completed cells and the orphan must never be repeated. Only the 271
untouched cells could become eligible after separate, future author approval.
Fresh-worker isolation, durable claims, completion markers, telemetry,
representation-only comparisons, no replacement, and prospective systemic-stop
rules remain requirements, not permission to execute this draft.

Two issues require explicit prospective review before any future execution:

1. Orphan-aware archival/routing must preserve the unknown cause without
   inventing a worker exit, missingness event, terminal record, or successful
   integrity comparison. The 15 untouched gated cells for seed 12014 have no
   completed shared ungated reference. Existing V2 handling does not silently
   authorize treating this orphan as an evidenced native/other technical exit
   or substituting another control.
2. Even if every untouched cell later completes, the maximum is 479 completions
   plus this one orphan. The registered all-480-complete analysis gate therefore
   remains unsatisfied under the unchanged no-rerun rule. This draft does not
   relax that gate, introduce available-case primary tests, or impute outcomes.

No clean/moderate/strong aggregate effects, paired tests, Holm corrections,
five-checkpoint replication conclusion, offline/closed-loop relationship, or
asymmetry conclusion was calculated. **W9 remains unresolved.** Experiment A,
A3, Experiment C, and manuscript revision are outside this archival task.

**STOP after verified archival commit/push for author review.**
