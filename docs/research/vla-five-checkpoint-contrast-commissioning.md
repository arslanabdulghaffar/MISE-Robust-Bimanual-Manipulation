# Experiment B — execution and analysis freeze

Scientific base: `f5f244702b76d17f03cc5ec73e8b7bd7543b8942`. The author
authorization is preserved in [phase11-author-approval.txt](phase11-author-approval.txt).
The earlier draft remains unchanged. The new final protocol, source/checkpoint
hashes, seed audit, analysis implementation and tests must be committed and
pushed to private `research/main` before the first study environment. No
separate simulator sanity or prediction run is included in this authorization.

## Fixed population and scientific boundary

The assigned population is 30 fresh environment seeds, 12001–12030. Each has
one shared ungated episode followed by checkpoints 42, 123, 2026, 3407 and 7777,
each in clean, moderate (contrast ×0.5), strong (×0.25) order: 480 episodes,
450 gated and 30 shared controls. The experimental unit is the environment,
not each condition, model, image or authorization call. All five pre-existing
corrected checkpoints are retained; this is not a best-checkpoint selection.

Experiment A remains a separate, frozen negative monitoring study. Experiment
B asks about gate-input visual sensitivity in nominal scenes, not detection of
physical invalidity, general-purpose VLM reasoning, learned motor control or
safety. Manuscript revision and Experiment C remain deferred. No model, command,
normalization, controller, evaluator, recovery, legal set, timeout or corruption
strength can be changed in response to these outcomes.

## Unchanged execution, passive evidence additions

The new runner imports the existing `run_vla_closed_loop_contrast.evaluate_episode`
function without changing its source bytes and never invokes the old CLI. It
supplies the new population and variant identifiers. The existing scene XML is
read by its verified hash, rather than regenerated; inherited scene builders,
physical code, checkpoint bytes, and gate preprocessing are bound in provenance.

Two scoped adapters are restored in `finally`:

- The original `GateFrames` class receives a new output directory only for
  prespecified seed 12001 and each of its 15 gated cells. It saves the exact
  already-reached raw/gate RGB arrays; it does not render new observations.
- The original research-side `gate_semantics` result is preserved field for
  field, with passive completed-ID, legal-set, camera and shape metadata added.
  These additions do not enter the prediction or the production authorizer.

The unchanged evaluator retains its legacy diagnostic `phase5-...` episode-ID
prefix; each new result separately records the actual Experiment-B study ID,
condition, model and environment seed. The legacy prefix is not a reused result
path or scientific cohort. Persistent recovery memory and memory writes remain
disabled, so this label does not select a recovery policy.

Native RGB256 is copied and passed through the frozen PIL contrast operation,
then the unchanged planner performs its bilinear128 resize and normalization.
Only that separate gate image is transformed. Controller localization,
verification, recovery and evaluator inputs are unchanged. Camera-array hashes
are checked before/after inference. The direct-object-write check covers the
four free-object qpos blocks (28 values); it is not a proof about every possible
simulator variable or every software side effect.

Shared ungated comparisons check matched initial state/randomization and all
observed common controller-render prefixes. Ungated execution has no gate
callback, so it has no authorization-boundary action digest to invent. Every
non-rejected gated episode is additionally required to match the complete
ungated action/physics hashes and physical endpoints. Corrupt versus same-model
clean comparisons check action/physics/control/render/raw-image prefixes at
each common reached authorization boundary. Thus, where clean proceeds, the
full ungated/clean match and clean/corrupt prefix match form the evidence chain.
Neither later actions nor later physical success are imputed after a veto.

## Operational lifecycle and interruptions

One fresh native worker process is created per environment block (at most 16
sequential episodes), with one live MuJoCo environment at a time and no other
research workload during physical collection. Parent and worker locks prevent
overlapping launches within this study. Each checkpoint is loaded once when
first needed in that block; all actual calls are retained, with no warmup or
discard. Up to 150 genuine first calls therefore occur, rather than five under
one global preload. The analysis reports first-call and later-call latency
separately as well as all-call summaries. Timing is descriptive, not a hardware
speedup comparison or an independent-trial analysis.

Before environment creation, an exclusive per-cell claim binds its identity
and frozen hashes. After evaluation returns and its `finally` closes the
environment, the result is exclusively written and fsynced. A separate
completion marker binds result and claim hashes. Worker exit and log hashes are
also archived. Resume skips only fully validated immutable completions. An
incomplete claim, worker exception or integrity divergence is retained and
halts automatic continuation: no automatic retry, replacement, outcome-based
exclusion or repair is permitted. Ordinary physical failures and learned gate
rejections are study outcomes and do not stop collection. Any interruption
requiring new authority must be reported, not silently resolved by rerunning.

No assigned denominator is reduced after an interruption. An incomplete
population cannot receive the registered completed-study primary analysis.
All outputs occupy the new `vla_five_checkpoint_contrast` namespace; the latest
author's canonical study/analysis filenames take precedence over prospective
`v1` aggregate names in the old draft. All existing artifacts stay untouched.

## Prospective analysis

Each model is reported separately first, with clean/moderate/strong success
counts out of 30, marginal Wilson95 intervals, rejection counts and first
rejected boundary/predicted-class distributions. For each of the ten within-model
clean-to-contrast comparisons, retain all four matched binary counts and report
contrast minus clean in percentage points, the nominal Tango paired-score95
interval, exact two-sided McNemar p and Holm-adjusted p across the complete
ten-comparison family. The score intervals are approximate and unadjusted;
the paired tests are exact. See the [validated method](paired-binary-interval-method.md).
Zero discordance does not establish equivalence or noninferiority.

Finite-panel means, sample SDs and ranges are descriptive and conditional on
these five fitted models. No extra environment bootstrap or five-point
correlation is planned. Shared ungated comparisons provide descriptive matched
tables only: one control per environment does not become five independent
controls. The offline strong-contrast join uses the existing per-condition
artifact and exact model hashes, not new inference. Its population differs
from the new closed-loop block, so it is descriptive, not a paired predictive
validation or a general correlation claim.

Machine-readable publication data retain every model × environment × condition,
the observed outcome, first rejection, prediction, phase-reached state and
offline/closed-loop panel. Rejected and future unexecuted phases are explicitly
distinguished; future phases are `UNOBSERVED`, not tested failures or successful
acceptances. No final journal graphics or manuscript changes are produced.

## Pure verification and final stop

Commissioning uses synthetic/published-reference tests only: complete ordered
population, source-preserving passive adapters, exclusive outputs, incomplete
claim refusal, frozen contrast/pixel isolation, binary-score reference cases,
matched population validation and complete-family multiplicity. There is no
study-seed debugging, extra sanity episode or calibration inference.

After all assigned episodes, integrity verification, analysis and study report,
commit/push the completed evidence and stop for author review. Any conclusion
about cross-checkpoint replication or asymmetry between physical invalidity and
visual corruption must follow the observed data, including null, reversed or
checkpoint-specific findings.
