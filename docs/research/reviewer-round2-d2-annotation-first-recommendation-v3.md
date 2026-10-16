# D2 access boundary and annotation-first recommendation v3

Prepared 2026-10-16 (Asia/Seoul). Measurements: 2026-10-15 UTC.
Status: **RECOMMENDATION ONLY — NO SCIENTIFIC EXECUTION AUTHORITY**.

**Recommend completing and properly freezing the genuine human annotations
before D2.** Current workspace tools have verified privileged access, the
labmate's privileges remain unknown, and no non-annotating custodian is
confirmed. Early D2 separation therefore cannot presently be certified. This
recommendation follows the existing annotation-before-inference condition;
it changes neither the scientific protocol nor any authorization flag.

The author confirms use of development tools and remote-server access, asks
for actual workspace checks, and explicitly permits this recommendation if
secure separation cannot be established. The exact response is retained in
the [v3 evidence bundle](../../artifacts/research/reviewer_round2_d2_access_boundary_v3/author_access_response.txt).
It does not approve scientific execution.

## Verified permissions and their limits

Fresh checks on this workspace establish:

| Observation | Result |
| --- | --- |
| Current tool subprocess real/effective UID and GID | 0; supplementary group 0 |
| Effective capability mask | `00000000a00465fb`, including `CAP_DAC_OVERRIDE` and `CAP_FOWNER` |
| Effective read/write/search checks | All true for the project, scientific private annotation root, response workspace, both role directories and prospective D2 parent |
| Private directory ownership/modes | root-owned `0700` |
| Scientific D2 result namespace | Absent |
| Annotation service | Existing PID 36371, UID/GID 0, listening on `127.0.0.1:8765` |

The checks used effective-ID `os.access`, directory metadata and selected
process metadata. They did not list private directory contents, open responses,
credentials, maps or logs, inspect completion/progress, log in, or send requests
to the live service. The [audit](../../artifacts/research/reviewer_round2_d2_access_boundary_v3/effective_access_audit.json)
retains the exact observations.

These results prove a privileged path through the current project tooling.
They do not identify either human's separate SSH principal or establish every
external storage/control-plane permission. Labmate access remains unverified.
They also do not prove that anyone has viewed prohibited material.

Owner-only permissions cannot exclude the same owner/root-controlled tool
session. Linux documents `CAP_DAC_OVERRIDE` as overriding discretionary file
read/write/execute checks and `CAP_FOWNER` as overriding specified ownership
checks. This audit relies on measured access to the named directories, not a
claim that container root overrides every possible host security boundary.
[Linux capabilities reference](https://man7.org/linux/man-pages/man7/capabilities.7.html).

## Practical route now

1. Keep D2 execution, D1 final-test predictions and scientific effect analysis
   stopped. Continue the two independent 200-item annotation forms using only
   each person's own browser role and frozen package. This instance supports
   one active operator session; save and sign out before the other person logs
   in. No server setting or session was changed by this audit.
2. During annotation, keep both annotators away from private maps, simulator
   ground truth, model predictions, future outcomes and one another's answers.
   Restrict ongoing project assistance to source/metadata and synthetic work.
   Avoid privileged inspection of those materials through terminals, notebooks
   or agents. This is a procedural precaution, not a verified technical denial
   on the current root-controlled workspace. Actual exposure must be reported
   honestly during the freeze review; finishing first cannot undo earlier
   disclosure, and no disclosure is inferred here.
3. After each human genuinely finishes, validate each form against its own
   original package, identity and receipt, preserving original bytes. The UI's
   Finish action or `--verify-responses` alone is not the scientific freeze.
   The existing completion utility may initialize an absent binding or finish
   a validated recovery receipt, so it was not run against the live store as
   part of this read-only audit.
4. Resolve the existing ingestion gap through separately reviewed additive
   preparation: the two packages have independent orderings and different
   package hashes. Preserve those bindings and pair by opaque ID. Do not alter
   either original response to satisfy the legacy same-package-hash CLI.
5. Obtain a distinct, genuinely blinded third adjudicator when the existing
   rules require adjudication. Neither original rater nor AI can substitute.
   Retain unresolved states if an eligible adjudicator is unavailable. A
   deliberate undetermined response is valid form completion; it does not
   establish resolved scientific observability. Preserve the actual validator
   and D1 eligibility outcomes without changing judgments to obtain readiness.
6. Create a reviewed immutable annotation freeze binding the original packages,
   rubric, both responses and receipts, confirmed staffing, any required
   adjudication and derived provenance. Only an actual freeze satisfying the
   registered requirements can support the subsequent authority review.

The frozen requirement is
`observability.labels_and_rubric_sealed_before_inference: true` in the
[protocol](../../eval/research/reviewer_round2_experiment_d_protocol_v1.yaml),
line 433. The exact completion, reconciliation and ingestion limitations are
documented in the [future handoff](reviewer-round2-d2-future-handoff-v1.md).
No real form validation, comparison, adjudication or freeze was performed here.

## What would enable D2 before the freeze instead

An independently administered execution host and protected storage/backup
could support the earlier proposed parallel route, but only after a named
non-annotating custodian and effective exclusion of **both** annotators are
verified. Exclusion must cover shell, sudo/root, cloud/volume administration,
agent and notebook tools, logs, dashboards, repository artifacts, snapshots and
recovery keys. Author-review metadata and lifecycle counts can be shared;
predictions, physical outcomes, images and effect summaries must remain sealed.

A different directory or account inside a host still administered by an
annotator does not establish that exclusion. Credentials/keys controlled by
the same annotator do not provide independent custody. No such host, custodian,
key transfer, permission change or service migration was created here. With
none confirmed, the recommended route remains annotation first.

## Gates that remain after annotation freeze

Annotation-first sequencing removes the need to invoke an early-D2 sequencing
exception; it does not activate execution. Preserve the v1 preparation and its
proposed amendment unchanged. The current v1 guard explicitly binds that
amendment and approval schema. A later separately reviewed authority/version
must bind the actual annotation freeze and chosen sequence; do not silently
relabel the parallel package as an annotation-first authority or bypass its
checks.

The exact 900-cell design, frozen checkpoints, controller/gate semantics,
sequential lifecycle checks and no-retry rule remain unchanged. Matching
Python/Torch/CUDA/MuJoCo/renderer, verified resources, backup and restoration,
explicit scientific approval, and committed/pushed authority bytes verified
against the live private research remote remain prerequisites. Annotation
freeze does not waive backup, authorization or ordinary access protection.
D1 inference and D1/D2/D3 effect analysis still need their own appropriate
authorities.

The previous [backup proposal](reviewer-round2-d2-access-backup-readiness-v2.md)
remains pending: 123.82 GB measured baseline excluding private areas, provisional
500 GB usable off-host quota subject to the recorded sizing formula and actual
private scope. No destination, quota reservation, backup or restore has been
confirmed. Existing response stores and scientific artifacts remain in place.

## Preservation and validation

HEAD remains `c7afc27b8c5651ac149a0a45482b01ff37628179`.
All 24 v1 and 11 v2 evidence-manifest entries were reverified unchanged.
The prior 149 preparation tests and 42 access tests remain retained evidence;
unchanged suites were not unnecessarily rerun. A fresh live private-remote
query again failed authentication. No checkpoint was loaded, no scientific
input was evaluated, and no response contents or annotation progress were read.

Only this additive report and the private
[v3 audit evidence](../../artifacts/research/reviewer_round2_d2_access_boundary_v3/evidence_manifest.json)
were created. Historical protocols, authorities, scientific source code and
annotation service were not changed. No commit or push occurred. D2 accounting
remains **900 assigned, 0 attempted, 0 completed, 0 technically missing and
0 integrity-failed**. `annotator_access_isolated` remains false; no scientific
approval is inferred from the latest author response.
