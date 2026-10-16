# Experiment D annotation validation and freeze readiness

Prepared 2026-10-16 UTC.
Status: **ORIGINAL SUBMISSIONS VERIFIED; HUMAN ADJUDICATION REQUIRED; SCIENTIFIC EXECUTION NOT READY**.

Both original 200-image submissions passed the frozen individual-response
validator and the existing completion-receipt contract. There are 32 disputed
observations requiring the confirmed independent third researcher. No original
answer, identity, receipt, rubric, package, historical authority or registered
scientific design was changed. No final scientific annotation freeze is claimed.

## Verified original submissions

For each role, verification checked the original package and its exact hash,
every assigned opaque ID, all four response fields, locked draft agreement,
configured identity, distinct identities, HUMAN declaration, independence and
blinding attestation, receipt revision, response SHA256/size, package-integrity
binding and validator PASS. Existing files were read without invoking the UI's
initialization or missing-receipt recovery paths. No login or server restart
was needed. Private bytes were rechecked before accepting the snapshot.

| Original response | Records | Bytes | SHA256 |
| --- | ---: | ---: | --- |
| Annotator A | 200 | 89,522 | `b3ac8f9c0993844fdc1c766862fe3b7d127096669d00a705e282dd8207a36cf5` |
| Annotator B | 200 | 95,692 | `3a1997074a002a63e16640a57a556b0776abedf6fd7876be834db804d6351580` |

The author separately confirms two genuine independent humans. Software
verifies the recorded identities and attestations; it does not independently
prove physical attendance or historical non-exposure. Names and response text
remain in private evidence rather than this report.

The additive [ingestion adapter](../../src/mise/reviewer_round2_d_annotation_ingestion_v1.py)
validates each response against its own original ordered package, then pairs
by opaque ID. It verifies identical per-ID images and boundary definitions;
it never substitutes one package hash for the other. All 406 exported public
files were matched to the existing export provenance. The 200 opaque bindings
were checked against the original private map and sealed observation records.
Historical Stage 1 authority identity `f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420`
is kept distinct from the later final-test execution wrapper authority.

Thirteen synthetic ingestion tests passed before real use, including opposite
orders/different hashes, missing/duplicate IDs, uncertainty, valid third-human
adjudication, rejection of either original rater or AI, and read-only receipt
verification. The private evidence records the initial driver's incorrect
authority-type comparison and the corrected historical binding; no scientific
input was repaired or scientific run retried.

## Independent pre-adjudication agreement

The frozen reconciliation compares exact category, cue and target visibility.
Rationale differences are preserved and do not trigger adjudication. No
registered chance-corrected coefficient or agreement threshold was identified;
none was introduced. These are descriptive human-agreement measurements, not
model accuracy, physical validity, or experimental effects.

| Field | Agreement | Disagreement | Exact agreement |
| --- | ---: | ---: | ---: |
| Category | 169 / 200 | 31 / 200 | 84.5% |
| Cue | 169 / 200 | 31 / 200 | 84.5% |
| Target visibility | 183 / 200 | 17 / 200 | 91.5% |
| All three jointly | 168 / 200 | 32 / 200 | 84.0% |

The private [agreement report](../../artifacts/research/reviewer_round2_annotation_freeze_preparation_v1/agreement.json)
retains the complete three confusion matrices, assigned denominators,
disputed IDs and each role's uncertainty counts. Uncertainty choices were not
dropped or treated as missing human entries.

## Required human adjudication and eligibility accounting

The author confirms a third independent researcher who did not perform either
original assignment and has not seen simulator ground truth, predictions or
experimental outcomes. The third researcher's specific identity and returned
attestation must still be verified when the submission arrives.

| Boundary | Assigned | Currently complete under frozen reconciliation | Awaiting adjudication | Agreed undetermined |
| --- | ---: | ---: | ---: | ---: |
| B3 | 100 | 84 | 16 | 0 |
| B5 | 100 | 81 | 16 | 3 |
| Total | 200 | 165 | 32 | 3 |

The 32-item handoff contains only disputed opaque images, unchanged boundary
definitions and the frozen rubric, with blank human-entry controls. It excludes
original responses/rationales, identities, source/assignment mappings,
physical truth, predictions and outcomes. The third researcher must make the
judgments independently; neither AI nor an original rater may substitute.

Give the third researcher only
[MISE-third-researcher-adjudication-32.zip](../../artifacts/research/reviewer_round2_annotation_freeze_preparation_v1/MISE-third-researcher-adjudication-32.zip),
not the containing private evidence folder. They should extract all files onto
their own computer and open `MISE-adjudication/index.html` in a browser. No
server, expiring link, account reset or network connection is needed. The form
starts blank. It supports explicit private draft download/reload; there is no
automatic saving. Keep the images folder beside the page.

Publication and archive verification passed for all 36 files (32 native images
and four handoff files). The package manifest SHA256 is
`4aa568b3fa0c093ea5ed76d95c08a21725cd4af7993544aeff9f5e7f85d6eb11`.
The 1,164,019-byte ZIP SHA256 is
`6e2ce043e2d3b783b620c7a24b4483088e83974e83f5984ca011ec86f52b4437`.
The private [publication report](../../artifacts/research/reviewer_round2_annotation_freeze_preparation_v1/adjudication_publication_report.json)
retains every file descriptor and confirms that all answer controls are blank.

The researcher must answer all 32 images, enter their genuine researcher ID,
and personally confirm the four independence/non-exposure statements before
downloading the completed JSON. After completion and attestation, return that
file privately to the project lead for unchanged validation and archiving.
Neither original annotator may influence the judgments or revise the returned
submission. Completion of this form does not itself create a scientific freeze.

The additive package-bound return validator rejects wrong package hashes,
missing/false attestations, either original rater's identity, and partial or
unexpected disputed-ID coverage. The project lead must still confirm that the
entered identity is the actual independent third researcher. Browser rendering
and downloads have not been verified in a real browser in this environment;
synthetic JavaScript interaction tests cover the form's draft/final gates.
The combined ingestion and handoff suite passes 64 synthetic tests, including
six JavaScript interaction tests and failure/no-overwrite tests for publication.
The Ceph filesystem rejected atomic no-replace directory rename; the compatible
method exclusively reserves a private directory, writes without replacement,
syncs files and directories, and retains any incomplete destination on failure.
Only the completed package and verified archive may be handed to the researcher.

The three agreed undetermined judgments are all B5 observations. They are
validly completed human forms but remain scientifically incomplete under the
unchanged reconciler. They are excluded from the disputed-item package because
the frozen reconciler selects agreed originals. Do not rewrite them, force
certainty, or silently use third-rater responses to override them. A third
researcher may also legitimately choose uncertainty on a disputed image.

After the third researcher completes the handoff, validate the exact package
binding, genuine distinct identity, independent/non-exposure attestations and
complete disputed-ID coverage. Preserve the original response and receipt
bytes and the third submission separately. Re-run the unchanged reconciliation
and record every unresolved state before preparing the final freeze. The
freeze must seal the actual labels and rubric before predictions; it must not
claim that a valid uncertainty choice establishes resolved observability.

No physical-truth or model-panel eligibility computation was performed here.
B3 currently has 16 unresolved disagreements. The registered primary analysis
later requires complete B3 accounting, its known physical-truth checks and the
full prediction panel, with at least 30 qualifying source pairs. B5 uncertainty
must retain its separate status and cannot be promoted into B3 evidence.

## Runtime, backup and repository readiness

The scientific runtime was provisioned separately from the annotation service
under `/root/project/.mise-experiment-d-runtime-v1`. Exact package, GPU and
empty-renderer validation is recorded in the
[runtime preparation report](reviewer-round2-scientific-runtime-preparation-v1.md).
This installation is preparation, not execution authorization or a measured
scientific throughput result. Resource reservations and the new execution
interfaces still require verification.

The author confirms that **no verified off-host or separate-volume backup
destination is available**. No remote backup or restoration test was performed.
A second directory on the same Ceph filesystem does not establish the required
separate backup. Existing research data was neither deleted nor modified.

The retained baseline is 123,816,747,586 apparent bytes. Metadata-only sizing
now measures the three previously excluded private scopes at 858,522 bytes.
The isolated runtime adds 6,910,431,928 apparent bytes outside that baseline.
With the existing 25 GB future-D2 planning allowance, two full generations and
25% margin require **389,320,095,090 bytes (389.32 GB), before later preparation
growth**. This allowance is planning, not a measured hard bound on future logs.
The runtime figure includes retained build and download files. Any backup that
instead retains only verified reconstruction inputs and the complete lock
must document and test that different restoration scope explicitly.

Provision a private encrypted **1 TB usable off-host repository** for comfortable
margin; the earlier 500 GB proposal remains a conditional minimum, not a
reserved quota. Use institution-controlled storage with explicit access lists,
version retention/delete protection, separate recovery-key custody and a
restricted annotation/adjudication area. The adjudicator should receive only
the blinded package, never backup/admin access. Verify the actual quota and
backup scope, perform a complete checked backup, restore into a separate empty
location, and compare file hashes, sizes and permissions before declaring
backup readiness. No placeholder destination or same-volume copy may count as
a successful off-host restore.

HEAD remains `c7afc27b8c5651ac149a0a45482b01ff37628179`. The private research
remote requires authentication; the fresh noninteractive query failed with
exit 128. The author intends to connect GitHub for this repository; the latest
connector check still reports it uninstalled, so access remains unverified. No credentials were
invented or disclosed, and no commit/push occurred. Authentication and live
private-remote verification remain pending; public `origin` is not a fallback.

## Separate execution proposals remain pending

The [exact pending execution proposal](reviewer-round2-experiment-d-post-annotation-execution-proposal-v1.md)
and two machine-readable preparations specify distinct scopes:

- [D1 final-test inference](../../eval/research/reviewer_round2_d1_inference_preparation_v1.yaml):
  200 records × 30 frozen models × five contrasts = **30,000 prediction records**;
  this includes the 20-model D1 panel and ten frozen progress references.
- [D2 annotation-first execution](../../eval/research/reviewer_round2_d2_annotation_first_preparation_v2.yaml):
  30 environments × five fits × two panels × three contrasts = **900 episodes**.

Both preparations keep all permissions false. Actual freeze, backup,
operation-specific approval and live-remote bindings remain pending. New
reviewed guards must admit the actual annotation freeze, bind selected models
to the registry, and bridge historical collection provenance without rewriting
it. The old D2 parallel-route authority cannot be relabeled as annotation-first.
No existing guard has been bypassed or activated.

**Next author actions:** have the independent third researcher complete the
32-item blinded handoff; confirm their genuine identity privately with the
returned submission; provision the backup destination; and complete private
GitHub authentication. Scientific execution approval should follow a verified
freeze and concrete reviewed readiness package. Experiment D is not yet
scientifically ready to resume inference or D2 episodes.

Evidence is retained in the private
[preparation bundle](../../artifacts/research/reviewer_round2_annotation_freeze_preparation_v1/).
Its [evidence manifest](../../artifacts/research/reviewer_round2_annotation_freeze_preparation_v1/evidence_manifest.json)
binds the original-byte copies, validation, handoff, tests and preparation files.
Original-input copies are owner read-only; this is a local preparation record,
not externally immutable storage, a verified backup or the final scientific
annotation freeze. The original response store remains untouched.
Scientific model calls, new collection, training, D2 episodes and experimental
effect calculations performed in this task: **zero**.
