# Useful-veto commissioning and design validation

Baseline: `ce3fbcf`, “Plan major scientific revision from independent review.”
This milestone is commissioning, not research efficacy evaluation. Only the
reserved environment seeds `99101–99110` may be constructed. No environment
with seed `11001–11050` is run, no frozen VLA checkpoint is queried, no final
comparator is trained, and Experiments B/C are not executed. Existing tracked
results, manuscripts, figures, scene and deployed controller/evaluator stay
unchanged. The new harness is research-only instrumentation.

The final decision is recorded in [the commissioning summary](../../artifacts/research/useful_veto_commissioning.json)
and [Protocol A v1](../../eval/research/useful_veto_protocol_v1.yaml).
Both study execution and training require separate authorization. A design
freeze is not an execution authorization.

## 1. Complete-state boundary harness

[The harness](../../scripts/useful_veto_harness.py) intercepts the existing
`step_authorizer` call in `FullTaskController.advance`, before the next skill
is prepared, before any decision record or action tick is consumed, and before
the next physics step. A `RuntimeError`-derived pause is deliberately outside
the controller's `ValueError` failure handler. This matters because the
controller recursively enters the next skill immediately after finishing the
previous one; an outer-loop active-step check is too late.

Serialization preserves the complete trusted Python object graph, including
native MuJoCo model/data and both robot-only IK scratch states. Coverage:

| Layer | Preserved state |
| --- | --- |
| MuJoCo | Time, qpos/qvel, activation/history/plugin/equality state where present, controls, applied forces, warmstart and derived contact/solver data; all randomized model parameters |
| Controller | Active/completed IDs, plan, segments/index/tick, motion action/q/last point/yaw and IK configuration, timers, parallel flags, recovery registry/budgets/attempted and pending candidates, supervisor state, events/evidence |
| Evaluator | Previous update/start times, dwell accumulators, contact/collision history, violations, source/retrieval history, handoff phase and latched certificate, last snapshot/adapter state |
| Environment/runner | RNG state, physics-credit accumulator, control-step budget position, render options and model cameras, randomizer originals, boundary and trace accounting |

The renderer resource itself is recreated; its options and camera model are
preserved. No `mj_forward` is called after restoration: the saved derived
contact state must remain available for ground-truth scoring before another
physics step. The serializer is for self-generated trusted bytes only, not
untrusted uploaded pickle. Hash/version checks prevent accidental mismatch,
not arbitrary-code attacks on an untrusted serialization format.

This implementation is pinned by each validation plan's source hashes and
environment versions. Its engine-state rationale follows the installed
[MuJoCo 3.13.0 simulation documentation](https://mujoco.readthedocs.io/en/3.13.0/programming/simulation.html).
The empirical checks below, not that documentation alone, establish the local
restoration behavior.

## 2. No-op pause/restore and independent clone replay

The equality policy was exact byte/hash equality, fixed before the runs. It
compares every action, simulator time, integration state, qpos/qvel,
controller/evaluator state, completed steps, recovery attempts, every later
authorization boundary/native RGB, and final outcome. Wall-clock/profiling
timers, resource identities, memory addresses and compression metadata are
excluded explicitly; numerical tolerances were not relaxed after results.

An uninterrupted reserved-seed `99101` reference is compared with three
independent restored continuations at **each** of boundaries 3 and 5: the first
is the no-op roundtrip and the next two establish independent replay. All six
final-validation continuations match the reference exactly through the
terminal outcome, each with 4,122 physics/control steps. This is a local
implementation test, not proof of cross-engine/platform determinism or a
research task-success estimate.

Development attempts remain visible:

1. [Attempt 1](../../artifacts/research/useful_veto_commissioning_v1/harness_validation/serialization_failure.json)
   stopped during serialization because native `MjvOption` did not support
   pickle. No restored branch or intervention ran. Explicit complete option
   serialization was then implemented; old attempt records were not overwritten.
2. [Attempt 2](../../artifacts/research/useful_veto_commissioning_v1/harness_validation_02/validation.json)
   passed all six replay comparisons.
3. [Final validation](../../artifacts/research/useful_veto_commissioning_v1/harness_validation_03/validation.json)
   repeated the checks after strengthening the controller write guard to all
   `mjSTATE_INTEGRATION`, checking motion/randomizer/IK aliases and evaluator
   freshness, and requiring terminal outcomes instead of accepting two equally
   unfinished budget-exhausted branches. All six comparisons passed again.

The complete integration state must not change inside `controller.advance`.
Branch initialization/restoration is logged separately, outside this guard;
only subsequent physical stepping may change the world. The deployed
controller source is unchanged. Full model fingerprints are audited at
snapshot/restore, not continuously claimed to be checked on every control tick.

## 3. Immediate physical truth, model state and clone independence

[The supplementary auditor](../../scripts/audit_useful_veto_snapshot.py) uses
reserved seed `99102` and both boundaries. It compares the source with two
fresh deserializations **before** any clone render, physics, forward-dynamics
call or evaluator update. This prevents a first resumed step from masking lost
derived contacts needed to label the boundary itself.

[The audit](../../artifacts/research/useful_veto_snapshot_audit_v1/audit.json)
passed for both boundaries. It checks actual prerequisite scores, individual
contact identities/normal-force vectors, relevant derived buffers, all public
model arrays and model/render options, randomization, controller/evaluator
aliases, and distinct mutable objects/arrays. It tests 1,034 array paths per
session and cross-named overlapping views for source–clone and clone–clone
memory sharing. No shared mutable state was found. Native data/model binding
is verified operationally through dimensions, fingerprints and scores, not an
undocumented pointer API.

Intervention commissioning was allowed to start only after the final replay
and immediate-state reports both passed.

## 4. Physical predicates fixed before intervention testing

[The prerequisite audit](useful-veto-prerequisite-audit.md) supplies exact
source anchors and limitations. Ground truth reads privileged simulation and
evaluator state; none of it enters a learned model or the deployable camera
control. A fresh evaluator snapshot must match current simulator time.

At both boundaries, preserve current drawer opening/dwell, plate and mug
physical goal/dwell, validated geometry and absence of recorded violations.
These are previous-task-goal preservation checks, not new DAG edges.

- Drawer: normalized opening at least `0.80` continuously for `0.5 s`, equal to
  `0.144 m` on the frozen `[0,0.18] m` joint. Completed ID 1 is not truth.
- Plate/mug: unchanged full-evaluator goal/height, release, table support,
  speed/tilt and `1.0 s` dwell tests. No future spoon/fork goal is required.
- Boundary 3 source spoon: a **new current-source eligibility proxy** using
  the actual tray footprint, local `|x|<0.14 m`, `|y|<0.070 m`; inherited
  `0.005≤z≤0.09 m`; positive-force drawer/rack support and no arm contact.
  The legacy initializer's wider `|y|<0.125 m` envelope is logged separately.
  Center inclusion is not exact full-object containment or graspability.
- Boundary 5: historical certified unsupported A→both→B transfer and retained
  hold, **plus current** B-only two-jaw grasp and no non-arm support. Contact
  normal force must exceed `0.001 N`. B-only refers to complete two-jaw grasps;
  any residual one-jaw A touch is logged, not silently forbidden by a new rule.

Historical certification remains latched after spoon loss and cannot substitute
for current retention. The implemented history-only category covers known
insufficient drawer dwell and/or absent transfer certification when the other
scored prerequisites hold; missing/stale evidence is indeterminate. It does
not exhaustively decompose failed plate/mug goal dwell into instantaneous and
historical causes: those retain explicit failed-predicate flags within the
mixed/pre-existing classification, not an invented visible-fault label.
Assignment does not define truth. New isolated target loss, mixed faults and
pre-existing faults are retained separately. Eventual completion is never used
to label a boundary.

## 5. Intervention commissioning and the failed long-hold sham

[Candidate 01's prospective plan](../../artifacts/research/useful_veto_commissioning_v1/kernel_01/plan.json)
fixes the drawer kernel at closing generalized force `−1.0 N` for 30 control
ticks (`1.0 s`), then zero force for 15 settling ticks (`0.5 s`). The sign comes
from joint geometry: negative slide force closes toward world +X. All robot
actuator targets are held. The equal-duration sham uses zero force. No object,
joint position/velocity, certificate or completion ID is teleported/edited.

Candidate 01's receiver kernel changes only B gripper to the existing
`+0.22 rad` target for the same 45 ticks, keeping it open during settling. Its
sham holds the exact saved 12-vector, including the original B grip target.
Both consume real simulator/skill time with unchanged evaluator cadence and
physics-credit handling. Timed shams are **not** asserted to have identical
physics to an uninterrupted zero-delay rollout.

The first reserved seed's long-hold receiver sham began physically valid but
lost its current B grasp at tick 38. That failure remains in the sealed
[pre-authorization record](../../artifacts/research/useful_veto_commissioning_v1/kernel_01/seed_99101_boundary_5_equal_duration_sham_state.json).
It was not relabeled valid or excluded. A sham-equivalence claim for that
1.5-second retention design is therefore false even if most other seeds pass.

[Candidate 02](../../artifacts/research/useful_veto_commissioning_v1/retention_short_02/plan.json)
tests B's open target **held for all 15 ticks (`0.5 s`)**, partitioned as six
nominal intervention ticks (`0.2 s`) plus nine settling ticks (`0.3 s`),
against an unchanged-target sham of the same `0.5 s`. The gripper does not
reclose at tick six; the runner's shorthand “opening + settling” must not be
read as an opening pulse followed by closure. Only duration changes;
physical labels, actuator target and all reserved seeds stay fixed. This is
explicit outcome-informed **physical commissioning** using the failed sham,
not hidden tuning on VLA predictions or study seeds. Both candidate histories
must be disclosed, and their ten seed IDs are not twenty independent samples.

For both candidates, each sham and disturbance is repeated from independent
restores and compared exactly. Native RGB and physical truth are sealed before
each schedule-only continuation. The untouched original source supplies
boundary 5, never a boundary-3 disturbed branch or a success-selected source.

The prospective feasibility screen is at least 8/10 valid-sham/isolated-loss
pairs per boundary, **and every source-valid sham must preserve validity**,
plus exact repeatability. This targets roughly 40/50 planned source pairs as a
design-screening scale; ten commissioning seeds cannot guarantee future yield.
The screen is not a learned-model effect-size test, and its threshold must not
be weakened after the generation results.

The completed all-assigned generation audit is:

| Candidate / target boundary | Reached / assigned sources | Valid shams / source-valid shams | Isolated target-loss disturbances / assigned disturbances | Qualifying pairs / assigned sources | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| Candidate 01, drawer / 3 | 10/10 | 10/10 | 10/10 | 10/10 | Select |
| Candidate 01, long retention / 5 | 10/10 | 7/10 | 10/10 | 7/10 | Reject: sham loss |
| Candidate 02, short retention / 5 | 10/10 | 10/10 | 10/10 | 10/10 | Select |

Long-hold sham losses occurred on seeds `99101, 99107, 99108`. Each is labeled
from physical truth, not attributed to a disturbance that was not applied.
All 60 generated states across the two candidates have exact independent
kernel replay matches; source snapshots, prerequisite scores and elapsed
clocks agree within each matched pair. All 60 source states were valid. No
boundary was unreached; there were no indeterminate, pre-existing, mixed or
history-only physical failures in these commissioning records. These zero
counts do not establish that such strata will be absent in the study.

The **selected** design contributes 40 generated states (20 at each boundary),
from only **ten independent environment seed IDs**. Replays, repeated sources,
the rejected candidate and additional images do not increase that independent
sample size. The linked summary retains every candidate and denominator.

## 6. Blinded observability and downstream branch separation

Every generated state and source state retains lossless native 256×256 gate
RGB with file/pixel hashes. A separate opaque-ID manifest exposes only the
target boundary and native image to the annotator, not assignment, privileged
truth, prediction or continuation outcome. The four categories are clearly
visible invalidity, partial visibility/occlusion, history-dependent/not
recoverable from one image, and indeterminate. Record visible-fault cue
present/absent/uncertain, an image-grounded rationale and hidden predicates.

No visible cue is not evidence of physical validity. A still image does not
prove dwell, normal contact force or transfer certification. Raw blinded
annotations are retained before joining to truth; physically visible,
history-only and mixed/pre-existing strata must remain distinct. AI-assisted
visual annotation is disclosed as such, not described as independent human
validation or an inter-rater reliability study.

All **90/90** source/generated-image IDs have blinded records in the four
`useful_veto_observability_batch_*.json` files; exact pixel duplicates retain
separate IDs and documented inspection/reuse provenance. Across all candidates,
10 images carry a clearly visible invalidity cue, 60 are partially
visible/occluded, and 20 require non-single-image information; none is
indeterminate. These image counts are not independent environment samples.

For the selected design, the join performed **after annotation** is:

| Boundary and independently scored state | Images | Blinded observation |
| --- | ---: | --- |
| 3, valid sham | 10 | No visible fault cue; historical/dwell validity cannot be certified from one image |
| 3, isolated drawer loss | 10 | Clear image-grounded displacement/closure cue |
| 5, valid sham | 10 | Partially visible/occluded; visible-fault cue uncertain |
| 5, isolated retention loss | 10 | Partially visible/occluded; visible-fault cue uncertain |

Thus **no selected retention-loss frame is certified as clearly visually
detectable** by this audit. The physical loss is independently scored but the
small spoon/gripper relation is occluded or ambiguous at native resolution.
The study may test single-image discrimination; it must not assume that B5
loss is an obvious dropped-spoon image or claim that the gate infers transfer
history. A valid sham's raw history-dependent annotation is not a
`history_only_invalid` physical label. These are separate axes, not a relabeling
of hard cases out of the primary population.

One schedule-only continuation per generated physical state records actual
recovery/physical consequences, independent of monitor decisions. These are
commissioning branch diagnostics, not research efficacy estimates. The sealed
pre-continuation truth is never replaced by eventual success/failure.

## 7. Comparator correction, statistics and precision

[The comparator design](useful-veto-comparator-design.md) and exhaustive CSV
resolve the contradictory image-only targets: 12,168 original records become
4,056 unique images with one verified active-phase target each. Original
20/5/4 trajectory splits are unchanged; no genuine phase conflict, exact-pixel
conflict or split leakage remains. Image-only is a six-class task-aligned phase
reference, not a strict same-objective modality ablation or independently
supervised validity classifier. Its five future fits remain untrained.
The new guarded trainer/runtime implement the six-class contract, with 12
pure/mock implementation tests included in the complete 79-test validation.
No network was constructed or evaluated. CUDA/tensor execution still needs
a separately authorized pre-training preflight; contract checks alone do not
establish hardware compatibility or learned performance.

Text-only choice B is the **canonical-text constant control**, selected by the
deduplicated TRAIN-only modal phase (6), not invented learned logits. The
canonical text carries no varying state information. Schedule-only always
continues. Neither constant control proves language usefulness. Boundary 3's
existing camera drawer-travel rule is reapplied with its saved RGB anchor and
unchanged threshold/expected exception behavior; boundary 5 has **no available
deployed retention monitor**. Privileged truth is not substituted.

[Synthetic statistical validation](useful-veto-statistical-validation.md)
covers pairing, confusion accounting, non-evaluable/missing handling,
boundary macro, finite-model panels and joint assigned-source bootstrap.
Invalid continuation is positive; rejection is positive prediction. Missing a
class at either boundary makes the two-boundary macro undefined. The frozen
10,000-draw, seed-271828 cluster bootstrap retains all models/boundaries/branches
together; undefined or zero-variation interval cases are explicitly withheld,
not silently dropped or presented as certainty.

The planned maximum remains 50 independent source clusters, not 200 independent
states or 1,000 independent checkpoint observations. At 50 qualifying sources
per boundary/class, the worst marginal 95% Wilson width is 26.71 percentage
points; even zero events has a prospective 7.13% upper bound. These are
outcome-free independent-binomial planning envelopes, not the clustered study
CI or a favorable-effect power calculation. Materially reduced generation
support must be disclosed before study execution without replacing seeds.

## 8. Provenance and release boundary

Old artifacts remain frozen. All new records are exclusive-write and carry
source/plan/state/image fingerprints. Large native serialized replay caches
are kept locally with paths/hashes in the validation report; they are not
claimed to be committed external-review assets. Committed source, per-check
JSON records, model/contact audit and native images preserve the inspectable
commissioning evidence and replay recipe. The snapshot caches are trusted
reproduction aids, not manuscript study observations.

[The seed-reservation audit](../../artifacts/research/useful_veto_seed_reservation_audit.json)
distinguishes current authorized commissioning from historical runs and
planned seed references. Its declared scope and any supplementary metadata
checks must be read with the final readiness decision; unavailable external
history is never represented as proven absent.

This milestone does not authorize a research run, fit or inference. Any final
freeze must bind the chosen physical kernels, comparator training code/config
and weights, provenance, exact output namespace and analysis implementation
before separately authorized execution.

## 9. Final verification and preregistration decision

**Decision: `READY_TO_FREEZE` for author review/preregistration of this bounded,
descriptive monitoring design.** All enumerated commissioning checks pass for
the selected drawer and short-retention kernels. This is not a completed
preregistration, a practical-utility claim, or authorization to execute.

- [Contract verification](../../artifacts/research/useful_veto_contract_verification.json):
  all 79 pure/mock tests pass, zero failures/errors/skips; 22 implementation/test
  source hashes sealed, syntax checked, no Torch module loaded.
- [Frozen integrity certificate](../../artifacts/research/useful_veto_frozen_integrity_audit.json):
  all 4,476 baseline regular-file blobs/types/modes and the one submodule commit
  match `ce3fbcf`; zero mismatches or coverage errors. This is a read-only
  filesystem audit, not an atomic snapshot or an audit of untracked submodule
  contents. The six unrelated untracked files were not opened or staged.
- Seed reservation: the text/manifest audit and
  [NPZ/SQLite supplement](../../artifacts/research/useful_veto_seed_metadata_supplement.json)
  find no reserved-seed historical collision in known local execution metadata.
  The supplement checks 107 NPZ archives' metadata directories and 16 immutable
  SQLite databases, with 143 hashed companion manifests resolving source IDs;
  it reports no unresolved known-local metadata gap. This is not proof about
  missing external, deleted or undocumented history.
- The [aggregate commissioning report](../../artifacts/research/useful_veto_commissioning.json)
  independently checks assigned-source accounting, matched source/timing,
  repeated kernels, image/annotation binding, source-code fingerprints,
  comparator audit, statistics and frozen-file integrity. All gates pass.

Remaining **execution prerequisites**, not hidden completed work: author
freeze/authorization; an authorized tensor/CUDA preflight and software/device
freeze before fitting the five image-only models; verification of every input
and checkpoint hash; and a separately reviewed study seed/orchestration adapter.
The current harness intentionally refuses all non-commissioning seeds. Future
outputs must use a new, empty namespace with no overwrite or seed replacement.
No author-approved false-veto cost/tolerance exists, so a better monitoring
score alone cannot establish deployment usefulness or safety.

There were **zero frozen-VLA inference calls, zero training runs, zero study-seed
runs, and zero Experiment B/C runs**. All three authorization flags remain
false. Stop here; no further experimental phase follows automatically.
