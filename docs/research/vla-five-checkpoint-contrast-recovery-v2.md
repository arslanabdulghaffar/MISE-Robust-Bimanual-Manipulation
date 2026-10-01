# Experiment B: prospective operational recovery V2

Base: `774bcbf1836613581afc952908035406ce12556a`.
Authority: `experiment-b-recovery-v2-author-approval.txt` (author wording
preserved; attachment CRLF line endings normalized to LF for this text archive).
The original scientific protocol, V1 amendment, results, comparison failure,
terminal record, prediction journal, telemetry, and stopped/counts-only analysis
remain immutable. Experiment A, A3, Phase 5, and manuscripts are out of scope.

## Scope

THIS AMENDMENT CHANGES ONLY OPERATIONAL REPRESENTATION COMPARISON AND
PROCESS ORCHESTRATION.
IT DOES NOT CHANGE ANY SCIENTIFIC FACTOR, STATE VALUE, MODEL, CONDITION,
SEED, ESTIMAND OR OUTCOME DEFINITION.

The population remains 480 assignments. The original seed12001 ungated result
and V1 seed12001 model42-clean result are retained, not rerun. The new queue is
exactly the original schedule's suffix `[2:]`, 478 unique cells in original
order. The second retained result still records its historical failed
`shared_ungated` isolation comparison. V2 validation does not rewrite that flag.

## Two representation corrections

`scripts/vla_contrast_recovery_canonical.py` defines a comparison-only immutable
tagged tree. Lists and tuples share a sequence representation; mapping keys and
numeric values are preserved; sequence order is preserved. Serialization-
equivalent NumPy scalars can become native scalars. Arrays, nonfinite numbers,
non-string mapping keys, and unsupported objects are rejected. No tolerances,
rounding, state edits, altered actions, or saved-result rewrites are involved.
Scalar JSON types remain explicit. Every comparison records type-aware raw
operands and the tagged canonical operands.

Protocol identity comprises repository-relative path and SHA256. Both file
identities are independently checked, including actual file length whenever a
`bytes` assertion is supplied. An optional length field does not create a new
identity, but an incorrect assertion still fails. Wrong paths, wrong hashes,
and wrong lengths remain integrity failures.

The regression tests explicitly reproduce unequal tuple/list dictionaries and
unequal path/SHA versus path/SHA/bytes dictionaries before applying the new
comparators. Changed values, sequence order, missing elements, paths, hashes,
and asserted sizes are negative controls. These are pure tests, not additional
scientific episodes.

## Execution and commissioning boundary

The new runner invokes the unchanged V1 one-cell worker function through
explicit, exception-safe scoped operational dispatch hooks. The evaluator,
controller, model, gate semantics, transforms, scene, seeds, independent
physical evaluator, and recovery remain unchanged. The hooks route authority,
reference loading, comparison-only views, and subprocess entry to V2, then
restore the original module globals. The V2 entry guard forbids both retained
cells. No child may execute a second episode.

The non-study commissioning schedule is prospectively fixed: seed992001 uses
the original 16 variants in order; seed992002 uses the first four variants in
order. The separately archived seed audit reports no collision within its
defined current-repository and retained-history scope. Commissioning is not
part of the study population and provides no scientific task-performance
estimate. A successful commissioning worker means clean native exit, valid
durable result/claim/journal, exact comparison checks, and successful parent
reconciliation—not physical success or accurate VLA prediction.

Unlike V1 commissioning, V2 uses the actual matched-reference path in both
commissioning and study modes: new tuple-valued runtime metadata is compared
with earlier JSON-loaded references. Each row also traverses the protocol
identity/independent-length boundary. The parent reloads and checks durable
results after every exit; the complete commissioning population passes through
that same validator before a commissioning PASS can be recorded. All five
checkpoint load paths and all three conditions are covered by 20 fresh workers.

The final amendment must bind the exact executed sources, tests, manifest,
commissioning records, seed audit, queue, and reconciliation implementation.
No study cell is authorized before those gates pass and the amendment is
committed, pushed, and verified against private `research/main`.

## Native runtime and missingness

The earlier SIGSEGV root cause remains **UNKNOWN**. The representation defects
do not explain it. One fresh worker per cell avoids the previously observed
between-cell transition but is not proof of a native-library repair.

A durable claim precedes native imports and evaluation. Gated workers load
their sole checkpoint before constructing their sole environment. Faulthandler,
stderr, actual exit status, prediction journals, and resource observations are
retained. No unusual prediction is filtered. A valid durable completion stays
complete even if subsequent process teardown fails. Claimed incomplete native
exits are `TECHNICAL_MISSING_NATIVE_RUNTIME`, not task failures; no retry or
replacement is allowed. Other technical missingness is separately classified.

The second new study-worker native termination triggers the unchanged systemic
stop, including post-completion native exits. Integrity errors, non-native
errors, parent/cleanup failures, and positive resource-health warnings stop
immediately. Missing metrics are reported as unavailable, not as evidence of
resource exhaustion or successful cleanup. No rule may be adapted after study
execution begins.

## Reconciliation and historical evidence

Every original assignment remains represented, including technical missing and
unstarted cells. Full numerical analysis requires all 480 durable scientific
completions **and** all frozen integrity criteria. Otherwise only assigned/
observed counts are reported; no available-case primary estimator is invented.

The historical failed comparison remains in its original result and in new
provenance records. A separately identified comparison-only analysis view may
contain its prospectively recomputed V2 validation for invoking the unchanged
registered numerical analysis. Scientific outcomes and all other original
fields remain identical; raw historical observations are never replaced.

Native image evidence spans the retained V1 model42-clean stream and the new
V2 streams. Reconciliation therefore needs explicit namespace routing, with
the same manifest/row/decision correspondence, complete selected-file inventory,
pixel and file hashes, dimensions, frozen contrast transform, and common-prefix
checks. No old images or manifests may be moved, rewritten, or regenerated.

The frozen paired estimands, exact McNemar tests, Holm family of ten, unadjusted
Tango intervals, shared-control interpretation, and descriptive five-checkpoint
offline join remain unchanged. Final V2 study/analysis/publication artifacts use
new versioned paths; all previous counts-only products remain archived.

## Completion gate

Preflight engineering note: two new, uncommitted test suites initially targeted
the same filename. The reconciliation suite was moved to its own filename and
the runner suite was reconstructed and reverified before any V2 commissioning
or study execution. No frozen source, result, journal, or historical evidence
was involved. Interim test-source hashes are not claimed as the final source;
only the final manifest-bound source and archived verification count establish
the commissioning gate.

This explanatory document is not execution authority. The V2 amendment and its
hash-bound verification/commissioning records determine readiness. Following
queue exhaustion or a prospective stop: reconcile, independently verify,
commit/push the new evidence, report facts separately from inference, and STOP
for author review. Experiment C and manuscript revision remain unauthorized.
