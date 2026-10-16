# Experiment D2 — execution readiness and author checkpoint v1

Prepared 2026-10-16 (Asia/Seoul). Status: **PREPARATION ONLY — EXECUTION BLOCKED**.

The registered D2 design is prepared for review, not activated. No scientific
D2 worker, checkpoint deserialization, model inference, simulator episode,
human annotation, real-label agreement calculation or scientific effect
analysis was performed by this preparation. GPU capability inspection imported
the installed Torch runtime without loading a model or running a forward pass.
The original scientific files, annotation service and human response stores
were not modified. The [sequencing review](reviewer-round2-d2-sequencing-review-v1.md)
records the scientific rationale and prior state in detail.

## A. Repository and source integrity

Local branch: `research-paper`. HEAD:
`c7afc27b8c5651ac149a0a45482b01ff37628179`.
The working tree was already dirty: the annotation launcher and guide had
uncommitted edits, with seven unrelated/uncommitted files also present. Those
changes remain outside this preparation. New files from this mission are
additive and uncommitted; no approval archive, execution authority, commit or
push was created.

The configured research remote is
`https://github.com/arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation.git`,
target ref `refs/heads/main`. A live `git ls-remote research refs/heads/main`
attempt failed authentication with exit 128. Consequently the present live
remote HEAD and absence of newer remote work are **UNVERIFIED**. Cached local
tracking refs and historical publication receipts are not substitutes. The
public hackathon `origin` was not used for publication. Execution remains
blocked until exact reviewed bytes are committed, pushed and independently
matched to the live private research ref.

Independent byte checks passed for all 30 selected/reference checkpoint
payloads (1,372,425,665 bytes), 25 training-provenance files, 400 registry
metadata/immutable-selected-epoch bindings, 217 protocol source bindings,
13 simulation STL assets, three training seals and seven additional
dataset/freeze/commissioning bindings. No checkpoint was deserialized.
The SO-ARM100 gitlink and checked-out submodule HEAD match
`eecbe3e0a9ebb23e25ad7b2759b03884c6660903`.

| Scientific identity | SHA256 |
| --- | --- |
| Frozen review protocol | `71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2` |
| Complete 25-fit model registry | `8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d` |
| Historical training authority bound by that registry | `f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420` |
| Final Stage 1 provenance proof | `5ca07b1e38e356106c5e23d546ab7d3f28725ddb5fdeedb5d761c5c891636235` |
| Canonical ordered 900-cell matrix | `bd3ace3aee197e5fa0ca413bde2f543faab4d3785d25f4fd781f4e707a0663d5` |

Full model paths, immutable hashes, byte counts and per-file results are in
[model_asset_integrity.json](../../artifacts/research/reviewer_round2_d2_preparation_v1/model_asset_integrity.json)
and the [execution preparation manifest](../../eval/research/reviewer_round2_d2_execution_preparation_v1.yaml).
The historical training-authority hash
is distinct from the frozen review-protocol hash; neither is substituted for
the other.

Historical validation source 14128 retains its recorded
`RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN` qualification. Its outer-process
exit/reap state remains `UNKNOWN_NOT_DURABLY_RECORDED`; this preparation does
not turn recovery evidence into a retrospective clean-lifecycle claim. That
known historical limitation is preserved separately from the new D2 accounting.

## B. Completed study state and remaining gates

Confirmed from committed metadata, seals and byte bindings:

- D1 TRAIN/VALIDATION: 130 sources, 520 records, split 400/120.
- Twenty D1 fits and five augmented D2 fits completed and frozen; all five
  original non-augmented progress checkpoints are unchanged.
- The complete registry contains all 25 scientific fits and five references;
  the freeze remains commit `513c946e8aabda016f99e4cb15409160dc79d2ac`, event 472.
- D1 final-test collection contains 50 sources and 200 boundary observations;
  the retained seals account for 200 once-only schedule continuations.
- The canonical scientific D2 namespace is absent. The retained final proof
  records zero D1 final-test inference, D2 scientific episodes and D3 analyses.
  This is evidence about the inspected local state, not an authenticated
  assertion about unknown external or newer remote work.
- Six historical non-study D2 commissioning workers passed their hash-bound
  lifecycle checks. They were not rerun. Their synthetic augmented checkpoint
  and non-study seeds cannot count as scientific D2 trials.

The current mission states that two genuine humans are independently annotating.
Their identities, independence, progress and access privileges were not inferred
from UI files or inspected in private response stores. Confirmation of staffing,
actual access separation and a backup destination was requested and remains a
readiness gate unless separately supplied. Owner-only files do not isolate
people who share unrestricted access to the same OS account.

The frozen protocol contains unqualified annotation-before-inference wording.
The additive [sequencing amendment](../../eval/research/reviewer_round2_d2_sequencing_amendment_v1.yaml)
therefore proposes a prospective exception only for fresh D2 closed-loop gate
calls. D1 labels, rubric, independent responses and required blinded adjudication
must still be frozen before D1 final-test or contrast-response predictions.
D1 primary analysis, D2 effects, D3 projections, Experiment C, second-task work
and manuscript result upgrades remain unauthorized.

## C. Exact prospective execution scope and accounting

The existing guarded runner's `--plan-only` output was inspected without
launching workers: 900 unique cells in the exact registered order. The retained
[assignment plan](../../artifacts/research/reviewer_round2_d2_preparation_v1/assignment_plan.json)
has raw-output SHA256
`794439c8003b4d7a174bf2adab06d5bc9d29bfaaa6e27749ebc755cf18c1c62e`;
its canonical cell-list hash is the separate matrix identity above.

Scope: ascending environments 15001–15030; for each, fitting seeds
`[42, 123, 2026, 3407, 7777]`; original then augmented panel; contrast
`[1.0, 0.5, 0.25]`. The independent unit remains the environment seed.
There is no expansion into capacity seeds, model selection, new fitting,
replacement, retry or automatic resumption. All paired physical/controller,
task-graph, evaluator, recovery, budget and success semantics stay frozen.
Only the designated learned-gate RGB input receives the contrast transform.

| Accounting in this preparation | Count |
| --- | ---: |
| Prospective registered cells | 900 |
| Scientific cell claims created | 0 |
| Scientific cells attempted | 0 |
| Scientific cells completed | 0 |
| Scientific technical-missing cells | 0 |
| Scientific integrity-failed cells | 0 |

Preparation/readiness blockers are not scientific missing episodes or task
failures. No scientific wall-clock duration or peak execution resource usage
exists for this mission. New operational code must stop on incomplete cleanup,
timeout, native crash, changed checkpoint, missing artifact or failed identity
verification, preserve the evidence, and require a separate recovery decision.

## D. Measured host and resource feasibility

The [host probe](../../artifacts/research/reviewer_round2_d2_preparation_v1/host_probe.json)
records actual UTC timestamps and capacity measurements. The device is NVIDIA
H100 NVL MIG 3g.47gb, with 49,794,777,088 bytes device memory, compute capability
9.0, CUDA available and BF16 capability reported true. The driver reports
595.71.05 with maximum supported CUDA 13.2. The installed Torch build uses
CUDA 12.4; the driver's maximum is not the installed runtime version.

| Runtime component | Current | Frozen record/requirement |
| --- | --- | --- |
| Python | 3.11.11 | 3.12.3 |
| Torch package | 2.5.1 | 2.14.0 |
| torchvision | 0.20.1 | 0.29.0 |
| CUDA runtime | 12.4 | 13.0 |
| MuJoCo | Missing | 3.13.0 |
| NumPy | 1.26.4 | 2.4.4 |
| Pillow | 10.4.0 | 12.2.0 |
| PyYAML | 6.0.1 | 6.0.3 |

Thus the actual device has the required reported capability, but the frozen
scientific execution path is **not ready**. No substitute CPU/FP32 path or
silent package-version amendment is proposed. An isolated matching scientific
environment must be restored and reverified before execution; the active
annotation environment must remain unaffected.

The additional [renderer probe](../../artifacts/research/reviewer_round2_d2_preparation_v1/renderer_probe.json)
could not discover OSMesa, EGL or GL through the system library lookup. This is
not proof that no library exists anywhere, and no renderer was constructed.
The frozen OSMesa runtime must be available and verified; an EGL fallback is
not proposed. The measured CPU model is Intel Xeon Platinum 8480+.

The host exposes 224 logical CPUs, but the container quota is eight CPU cores
and its memory limit is 49,999,998,976 bytes. Host-wide RAM is not the workload's
allocation. Repository storage reported approximately 307.9 TB available;
the overlay filesystem approximately 1.14 TB. These are measured filesystem
capacities, not user quotas, exclusive reservations or proof of off-host backup.
No backup location, access boundary, capacity or restore check has been verified.
The proposed new D2 guard uses a 5 GB minimum-free-space admission threshold;
that operational headroom is not a measured D2 output size or replacement for
the full retained-evidence/backup plan. Existing large D1 payloads remain retained.

Independent rehashing of 477 historical B lifecycle records confirms the
299-record clean/moderate timing cohort: mean 26.7940089538 seconds, minimum
20.7857786613 and maximum 134.6614838783. The retained D2 scenarios recompute to
5.196 / 8.373 / 33.665 hours for 900 sequential episodes. The expected scenario
uses a 25% allowance. These are historical planning estimates, not confidence
intervals or current-host measurements. New authorization, repeated checkpoint
hashing, logging, shared-storage and supervisor costs are additional; the six
commissioning fixture workers are not used to shorten the estimate.

## E. Reproducibility, preparation files and validation

Preparation adds two versioned YAML documents, a D2-specific authority validator,
a sequential runtime wrapper and CLI, synthetic authorization/lifecycle tests,
this report, the sequencing review, a future-research handoff and an additive
preparation evidence bundle.
The original D2 worker, generic authority, protocol, executor and historical
permission flags remain unchanged. The future activated D2 authority is a
separate file and is intentionally absent.

The preparation manifest binds the exact protocol, 25-fit registry, original
freeze event, final provenance, commissioning authority/report, seed audit,
sequencing amendment, ten D2 checkpoint descriptors, source/assets and execution
matrix. All execution permissions in the prepared documents are false. A future
approval must bind the exact prepared bytes and a current verified readiness
attestation; generic scientific permissions remain false.

The reviewed preparation manifest has SHA256
`5c64c4dab86547e947c8df5e78d89bd632c6cc780e24f5efea175efe810b8971`.
Its structural CLI check returns `PENDING_AUTHOR_APPROVAL`, with execution false,
no activated authority and frozen runtime versions mismatched. The separate
full bound-science check passed, including all selected/reference checkpoint
payload hashes, provenance and source/asset bindings. The new assignment plan
matches the existing runner's exact ordered 900-cell plan. These are preparation
verification results, not a ready-to-execute decision.

All 149 relevant synthetic tests passed: 64 new authorization/lifecycle tests
(19.062 seconds), five existing model-registry tests, 43 synthetic
analysis/accounting tests and 37 synthetic completed-annotation/export tests.
They ran under explicit scientific-runtime-import and repository-payload denial
guards. This validates interfaces on synthetic fixtures, not human labels or
real scientific outcomes. The retained
[preparation validation](../../artifacts/research/reviewer_round2_d2_preparation_v1/preparation_validation.json)
and [test report](../../artifacts/research/reviewer_round2_d2_preparation_v1/synthetic_authorization_tests.json)
record exact commands, import/read denial guards, final source hashes and output.

The wrapper records a private hash chain for every completed cell and requires
the parent to verify cleanup, result identity and child reaping before advancing.
It binds both raw logs and start/claim records, stops even when a timed-out child
eventually exits zero, and rejects adoption of a prior run by a new parent.
A final seal requires a fresh full-model/authority check and the complete
900-cell chain. Native failure does not establish simulator cleanup: only a
normal return through the unchanged executor's close-finally block does.

The [future-research handoff](reviewer-round2-d2-future-handoff-v1.md) specifies
the D1 completion/agreement/adjudication and result-ingestion interfaces,
D3 synthetic preparation, pending results outline and concrete future figure
specifications. It confers no inference, label-access or analysis permission.

All evidence is under
`artifacts/research/reviewer_round2_d2_preparation_v1/`, separate from scientific
cell outputs and the annotation application. Files are locally private and
remain uncommitted. Because the repository ignores `artifacts/`, any later
approved archival commit must explicitly select only the reviewed preparation
files; it must never sweep in human-response stores or unrelated artifacts.

The [evidence manifest](../../artifacts/research/reviewer_round2_d2_preparation_v1/evidence_manifest.json)
lists the reviewed files and their exact hashes. The nine additive repository
files are:

- `eval/research/reviewer_round2_d2_execution_preparation_v1.yaml`
- `eval/research/reviewer_round2_d2_sequencing_amendment_v1.yaml`
- `src/mise/reviewer_round2_d2_execution_authority_v1.py`
- `src/mise/reviewer_round2_d2_execution_runtime_v1.py`
- `scripts/run_reviewer_round2_d2_scientific_v1.py`
- `tests/test_reviewer_round2_d2_execution_v1.py`
- `docs/research/reviewer-round2-d2-readiness-v1.md`
- `docs/research/reviewer-round2-d2-sequencing-review-v1.md`
- `docs/research/reviewer-round2-d2-future-handoff-v1.md`

## F. Required author decision and next action

This is the proposed decision for review, **not an approval record**:

> Approve the exact versioned D2 preparation package and its prospective
> D2-only sequencing amendment for the registered 900 sequential cells:
> environments 15001–15030, fits 42/123/2026/3407/7777, original then augmented,
> contrasts 1.0/0.5/0.25, with the frozen ten checkpoint identities and unchanged
> physical/controller/gate/evaluator semantics. Permit only D2 closed-loop
> execution and lifecycle/integrity accounting while D1 human annotation
> continues independently. Preserve all D1 annotation-before-inference rules
> and prohibitions on D1/D2 effects, D3, new training, retries, Experiment C,
> second-task work and manuscript upgrades. Require verified runtime, resource,
> backup and annotator-access isolation, plus an exact separately approved,
> committed, pushed and live-private-remote-verified D2 authority before any
> scientific worker starts.

Execution remains blocked by absent explicit approval, unavailable authenticated
live-remote verification, the mismatched scientific runtime, and unverified
backup/resource/access-separation readiness. Approval of the scope cannot
override those technical gates. No scientific work may begin while any remains
unresolved. The next actions are to review this concrete package, resolve the
readiness facts and restore the frozen environment/private remote access, then
archive and independently verify the separately approved activation authority.
