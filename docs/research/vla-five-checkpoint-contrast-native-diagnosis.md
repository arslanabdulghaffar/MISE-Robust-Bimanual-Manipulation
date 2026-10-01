# Experiment B: native-runtime diagnosis and operational recovery

## Authority and immutable scientific state

The author's complete authorization is archived verbatim in
`experiment-b-recovery-author-approval.txt`. Diagnosis began from local and
private-remote HEAD `2a6466c7c28ae0358cfa7d62e26b0b59a52c6314`; the original
execution freeze is `600edc2e70bbaaf61289c8f28df04a848d02255c`.

The original protocol SHA256 remains
`f4e3d996d1e1ff29682885ec3d74204e630650b3e9a02ca6c0fdc6ad44958af2`.
The successful seed-12001 shared ungated result remains final, with SHA256
`7ac537f3ab55a197515ccf18bd39abb9a0ad2ad0055df253755fd6b7b7844d8d`.
It was not repeated. The population remains **480 assigned cells**, not 479.
The exact original-order suffix of 479 unstarted assignments is archived in
`artifacts/research/vla_five_checkpoint_contrast_recovery_queue.json`.

No model weights, scientific source, old result, manuscript, figure, Experiment A,
A3 analysis, or earlier Phase-5 observation was modified. Experiment C was not run.

## Non-study seed clearance and diagnostic provenance

`artifacts/research/vla_five_checkpoint_contrast_recovery_seed_audit.json`
clears reserved diagnostic seeds 990101–990120 against the scoped current
repository corpus and retained history. The audit inspected 3,313 current text
records and 2,329 historical text blobs across 92 retained commits; it found no
candidate seed collisions or parse errors. The six unrelated protected untracked
files were not opened, hashed, or staged. Seeds 990101–990106 were used for
transitions A–F; seeds 990111–990120 were prospectively assigned to commissioning.
Neither set contributes observations to the Experiment-B population.

The executed harness is `scripts/diagnose_vla_five_checkpoint_native.py`.
Its exact source, author-approval, seed-audit and original-protocol hashes,
execution HEAD, and unchanged core-dump configuration are in
`artifacts/research/vla_five_checkpoint_contrast_native_diagnostics_v1/diagnostic_plan.json`.
Each case ran in its own subprocess with Python faulthandler, captured combined
stdout/stderr, fsynced lifecycle events, and parent-observed exit/RSS information.
The parent did not import model or simulator libraries. No debugger was attached
to an original study worker or result.

## Observed lifecycle outcomes

| Case | Non-study transition | Seed | Exit | Observation |
|---|---|---:|---:|---|
| A | Environment create, three held-action steps, close, recreate | 990101 | 0 | Both cycles returned; identical post-step state digests |
| B | Renderer create, render, close, recreate | 990102 | 0 | Both cycles returned; identical stationary RGB digests |
| C | Model 42 load/CUDA/infer/delete, then model 123 | 990103 | 0 | Both models returned; repeated identical synthetic inputs gave identical phase/confidence within each model |
| D | Rendered environment close, then first model construction | 990104 | −11 | Environment close returned; no subsequent model-construction return event |
| E | Model load/infer/delete, then environment creation/run/render/close | 990105 | 0 | Entire sequence returned |
| F | Frozen ungated episode, durable diagnostic completion, then first model construction | 990106 | −11 | Ungated diagnostic completion persisted; no model-construction return event |

Raw case logs, fsynced event journals, per-case exit records and the summary are
retained in the diagnostic namespace above. Cases D and F have Python
faulthandler stack traces captured at SIGSEGV. These are not a native C/C++
backtrace. The 100 retained Python frame lines in D and F are identical and
explicitly truncated with `...`. The observed Python import stack includes
Torchvision/Torch Dynamo and `triton/knobs.py:15` importing `triton._C.libtriton`;
this identifies an execution location, not
the component that caused memory corruption or the underlying native fault.

**Fact:** the rendered-environment-to-first-model sequence reproduces SIGSEGV
on non-study fixtures. Environment/renderer recreation alone, sequential model
loading alone, and model-before-environment initialization returned cleanly in
the tested fixtures. **Inference:** avoiding the reproduced cross-cell sequence
by constructing a model before its sole environment in a fresh process is a
plausible operational mitigation. These observations do not establish the
root cause, prove which dependency is defective, or establish that the original
untraced crash had an identical cause. The original root cause remains unknown.
No scientific-code defect was established, and none was patched.

The recorded core limit was unlimited and the kernel core pattern targeted
`/usr/share/apport/apport`. That helper, `/var/crash`, and
`/var/lib/systemd/coredump` were absent in the accessible container; no
`core`, `core.*`, or `*.crash` file was found in the repository's top two levels.
No native core backtrace was available from those checked locations. This does
not establish whether inaccessible host-side crash information exists.

The repeated-state, repeated-pixel, and repeated-synthetic-prediction checks
above are limited deterministic fixture checks, not scientific task-success
tests or proof of all-platform deterministic execution.

## Isolated-worker commissioning

The initial prospective fixture manifest is
`eval/research/vla_five_checkpoint_contrast_recovery_commission_v1.json`.
It binds the exact worker source and seed clearance before ten sequential fresh
worker executions. The plan covers two ungated fixtures, all five frozen
checkpoints, and clean/moderate/strong paths; every fixture uses a distinct
non-study seed. Task success and classifier accuracy are not pass requirements.

The commissioned architecture leaves the original scientific evaluator and
passive semantic adapters unchanged. The child publishes its PID and waits;
the parent durably publishes an exclusive claim before releasing the child to
native imports and evaluation. A gated child constructs its policy before its
one environment. Every observed gate decision is journaled durably without
filtering; the journal must exactly match the completed result. The unchanged
evaluator closes its environment **before returning**, so completion publication
follows that close. This ordering is recorded explicitly rather than changing
the evaluator to mimic the illustrative authorization flow.

The initial implementation completed **10/10** commissioning fixtures with
zero native terminations. Its exact executed source is preserved at
`operational-source-snapshots/recovery-commission-v1.py.txt` (SHA256
`c06d1f62703d00753186fb6edb5d66f7536c998b20d39d97b6f02a7d8db3e169`),
alongside the unchanged v1 manifest and complete v1 output namespace.

An independent code review identified exceptional parent-handshake/publication
paths that could raise without guaranteed child reaping and exit publication.
This was a prospective operational hardening finding, not a failure observed
in those ten workers. The revised parent closes the handshake pipe, waits for
each launched child, preserves any valid completion, records the error, and
stops. It also stops on positive increases in container OOM counters or a reaped
worker PID still appearing in the GPU process query. Unavailable GPU metrics
are not interpreted as zero consumption or a diagnosed leak. A pure AST test
verifies the native child function is unchanged between the two revisions.

The revised commissioning manifest is
`eval/research/vla_five_checkpoint_contrast_recovery_commission_v2.json`,
with a separately audited fresh set of seeds 991111–991120. It binds the new
source before execution and preserves the first ten workers; it does not retry
or replace their observations. The revised implementation also completed
**10/10** fixtures with zero native terminations, no parent errors and no
positive resource-health findings. Independent audits of both rounds bind 93
retained files per round, all ten unique worker PIDs, all claims/completions,
exact prediction journals, logs, telemetry and source versions. Each round
contains 41 observed diagnostic prediction calls; none enters study analysis.
The audit files are
`artifacts/research/vla_five_checkpoint_contrast_recovery_commission_v1_audit.json`
and `artifacts/research/vla_five_checkpoint_contrast_recovery_commission_v2_audit.json`.
There are 20 distinct non-study seeds across the two manifests.

RSS, container counters, CUDA-device identity, and Torch allocator metrics are
operational lifecycle observations. Child GPU end metrics are measured after
the episode and before interpreter exit, with the policy still resident.
The external GPU-process query reports insufficient permissions for PID/memory
in this container, so post-exit device allocation cleanup cannot independently
be quantified. Parent-observed process absence establishes process reaping,
not measured zero GPU residency. No deployment-performance inference is made.
Observed child peak RSS ranged from 1,680,482,304 to 2,550,616,064 bytes in v1
and 1,674,215,424 to 2,549,469,184 bytes in v2; these are fixture-worker resource
measurements, not controller/VLA speed or edge-deployment benchmarks.

## Prospective study gate and interpretation

The versioned amendment is
`eval/research/vla_five_checkpoint_contrast_recovery_amendment_v1.yaml`.
It preserves the original 480-cell assignment, binds the exact 479-cell suffix,
and requires its own committed/pushed source authority before any resumed cell.
The final-source ten-worker commissioning gate passed. The reproduced D/F
transition is deliberately absent from the commissioned architecture; those
diagnostic crashes are retained, not recategorized as passing cases.

The prospective systemic stop is the **second new study-worker native
termination**, irrespective of signature and including a post-completion native
exit. A valid result/completion remains a scientific observation even if exit
later fails. A claim without valid completion after a native exit is technical
missing, never a physical failure or gate rejection and never retried. Parent,
integrity, non-native worker, or positive resource-health faults stop immediately.
Unavailable metrics do not establish a crash cause. A first isolated native
event permits continuation only under the amendment's explicit health/hash
checks; it does not authorize accumulating repeated missingness indefinitely.

Final accounting must include the preserved control, recovered completions,
technical missing cells, and any unstarted cells, summing to 480. Only a complete
480-observation population can invoke the original frozen numerical analysis.
Otherwise all complete-population estimates are withheld and only explicitly
denominated counts are reported. There is no available-case primary estimator.

This is a **pre-resumption diagnosis/commissioning report**, not the completed
Experiment-B result. Study execution remains subject to the final pure-test,
amendment-binding, commit, and remote verification gates. The eventual study
report and reconciliation artifacts, rather than this pre-execution document,
will record whether the queue completes or prospectively stops.

The final source passed **134 pure/synthetic tests**: 113 five-checkpoint
diagnostic/orchestration/reconciliation/analysis/visual-audit tests and 21
paired-binary uncertainty tests. The complete final transcript is
`artifacts/research/vla_five_checkpoint_contrast_recovery_verification_tests_final.log`.
These tests include temporary-filesystem provenance checks, no-overwrite and
no-retry guards, all-480 analysis delegation, counts-only missingness,
partial-CLAIM retention after a parent write error, and valid completion despite
unconfirmed GO delivery followed by mandatory parent-error stop. Independent
review found no remaining compatibility blocker. Tests did not run models or
simulated study episodes. The earlier intermediate test transcript is retained
separately; only the final transcript supports this final test count.
