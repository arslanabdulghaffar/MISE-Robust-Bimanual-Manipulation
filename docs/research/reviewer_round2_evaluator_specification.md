# Round-2 evaluator specification — committed-source audit

Status: **DESIGN ONLY; NOT EXECUTION AUTHORITY.** Baseline repository HEAD:
`000e0356926a20afac124aafaa574efbb5c46c91`; completed scientific evidence cutoff:
`16166b661d4d593e43d005cb24e2e7f35fc6487f`. This document extracts existing
definitions without changing them. No simulator, learned model, inference,
training, or scientific analysis was imported or executed for this audit.
Experiment-D runtime implementation and scientific validation remain future,
separately authorized work. Existing Experiment-A/B evidence is immutable.

## 1. Verification gate and corrected B5 wording

The initial author instruction described a B5 change **by** `+0.22 rad`. The
frozen source instead assigns an absolute target. Work paused on this
discrepancy; the author explicitly corrected and approved the description
**set saved action index 11 TO +0.22 rad for all 15 ticks** before this audit
continued. No historical code or protocol was corrected or rewritten.

| Required prerequisite | Verified definition and source |
| --- | --- |
| B3 drawer prerequisite | Normalized opening `>= 0.80`; the frozen slide range is `[0, 0.18] m`, hence `q >= 0.144 m`. This immediate predicate is only one component of full B3 validity. [Scorer](../../scripts/useful_veto_harness.py#L329), [configuration](../../configs/full_evaluator.yaml#L3), [scene](../../assets/generated/mise_full_task.xml#L221). |
| B3 disturbance | Apply `-1.0` to the drawer generalized-force entry for 30 control ticks; zero force for 15 more ticks; hold the copied 12 actuator targets. The committed protocol identifies the force unit as N. [Frozen specification](../../eval/research/useful_veto_protocol_final.yaml#L199), [implementation](../../scripts/useful_veto_harness.py#L386). |
| B3 sham | The same 45 ticks, evaluator cadence, and original targets, with zero drawer force. [Collector contract](../../scripts/collect_useful_veto_study.py#L44). |
| B5 disturbance | Copy the saved actuator vector and assign `action[11] = 0.22`; other 11 targets remain unchanged. Hold this absolute target for all `6 + 9 = 15` ticks. The last nine ticks do **not** reclose the gripper. Index 11 is arm B's gripper target because actions are arm A then B, six joints per arm. [Assignment](../../scripts/useful_veto_harness.py#L391), [integrity assertion](../../scripts/collect_useful_veto_study.py#L50), [joint order](../../src/mise/sim.py#L16). |
| B5 sham | Same 15 ticks with all original actuator targets unchanged. [Frozen specification](../../eval/research/useful_veto_protocol_final.yaml#L208). |
| Control / physics | 30-Hz controller, 500-Hz integration; actual scene timestep `0.002 s`; preserved integer substep accumulator. [Environment](../../src/mise/sim.py#L30), [step implementation](../../src/mise/sim.py#L95), [scene](../../assets/generated/mise_full_task.xml#L4). |
| Truth | Assignment is not validity. The read-only scorer evaluates current contact/pose predicates and retained evaluator history before inference or continuation; later success cannot change the earlier label. [Protocol](../../eval/research/useful_veto_protocol_final.yaml#L152), [scorer](../../scripts/useful_veto_harness.py#L300), [durable pre-continuation record](../../scripts/useful_veto_recovery_worker.py#L170). |

All remaining Section-D statements match these committed definitions after the
author's absolute-target correction. This is source verification, not a new
empirical verification of disturbance effectiveness on future seeds.

## 2. Evaluator identity, authority, and units

`FullTaskEvaluator` delegates to `TaskEvaluator` using
`configs/full_evaluator.yaml`, not the generic `configs/evaluator.yaml`.
The latter must not be substituted because its scene-specific goal geometry
differs. The adapter caches the latest snapshot and its `full_task_success`;
the evaluator reads simulator contacts and poses and does not supply learned
model inputs. [Adapter](../../src/mise/full_task.py#L768).

The source names position, time, linear-speed, angular-speed, and angle units
explicitly as metres, seconds, m/s, rad/s, and degrees; the scene compiler uses
radians for joint angles. Contact code reads `mj_contactForce(...)[0]` and
compares it with `0.001`, with no explicit conversion or unit metadata in that
function. The frozen Experiment-A protocol describes this threshold as
`0.001 N`, consistent with its metre/second scene convention. Thus report
**normal contact-force component > 0.001 in simulation force units (N under
the frozen protocol's unit convention)**, not an independently calibrated
hardware force threshold. Numerical cutoff and component are verified;
independent dimensional/calibration validation is **UNKNOWN / NOT PROVIDED**
by these committed sources. [Contact extraction](../../src/mise/evaluation.py#L256),
[protocol unit wording](../../eval/research/useful_veto_protocol_final.yaml#L166),
[scene units](../../assets/generated/mise_full_task.xml#L3).

## 3. Exact contact aggregation, grasp, support, and collisions

At each evaluator update, iterate the current MuJoCo contact list. Ignore each
contact whose normal component is `<= 0.001`; thresholding is per contact,
not on a summed force, averaged force, impulse, or vector norm. Tangential
components do not determine inclusion. The accepted contacts are aggregated
as sets/Boolean flags for that update; there is no force smoothing or contact
hysteresis. [Implementation](../../src/mise/evaluation.py#L256).

- Object identity uses the exact body IDs of plate, fork, spoon, and mug.
  Arm identity is inferred from body-name prefixes `arm_a_` and `arm_b_`.
- `arm_touch[object]` includes an arm if any qualifying arm-object contact
  exists, including a single jaw. Release requires this set to be empty.
- A complete grasp by an arm requires both named jaw-body contacts:
  `arm_<a|b>_gripper` (fixed) and
  `arm_<a|b>_moving_jaw_so101_v1` (moving), each with a qualifying contact.
  They need not share a contact point. Multiple contacts on only one jaw
  do not become a two-jaw grasp. No minimum grasp duration is applied at
  this instantaneous aggregation stage.
- `supported[object]` is true for **any qualifying non-arm contact**, not
  necessarily an upward load-bearing surface. A drawer brush or another
  non-arm body therefore prevents an unsupported handoff. There is no
  support-normal direction or minimum supported-weight fraction test.
- `table_support[object]` is true if any qualifying non-arm contact is with
  the geom named `table_top`. Placement separately requires release,
  geometry, stability, orientation, and dwell. Table support does not
  certify that the table is the only non-arm support.
- Cross-arm contacts are forbidden. Arm-object contact away from either
  recognized jaw body is forbidden. Arm contact with other non-arm,
  non-task-object geometry is forbidden, except recognized jaw contact
  with `drawer_handle`. Same-arm self-contact is not added by this rule.
  Pairs are represented by sorted geom IDs. A new active forbidden pair
  increments the collision count; persistent contact across updates does
  not increment it again, but disappearance and reappearance can. Any
  positive count latches the `forbidden_collision` violation.

These are explicit simplified-scene predicates, not general grasp stability,
force closure, collision-safety, or physical-support proofs. The configuration
sets both geometry-validation flags true; this is a frozen certification
flag, not an additional dynamic geometry validator in this function.
[Flags](../../configs/full_evaluator.yaml#L14),
[collision accumulation](../../src/mise/evaluation.py#L217).

## 4. Placement, drawer, and full-task requirements

All values below come from
[full_evaluator.yaml](../../configs/full_evaluator.yaml#L3) and
[TaskEvaluator.update](../../src/mise/evaluation.py#L192).

| Predicate | Exact threshold / operation |
| --- | --- |
| Drawer opening | `(q - lower)/(upper - lower) >= 0.80`, maintained for `0.5 s` of observed simulation time. No clipping of the normalized value is implemented. |
| Drawer manipulation provenance | At least one qualifying arm-A drawer-handle contact while normalized opening is strictly `> 0.05`; the historical flag latches. |
| Placement position | Body-center planar Euclidean distance `<= 0.02 m` from the specified goal center, and inclusive body-center height range below. Not full-object containment. |
| Placement stability | Linear body-speed norm `<= 0.02 m/s` and angular body-speed norm `<= 0.10 rad/s`. |
| Mug orientation | Tilt of local Z from world Z `<= 15 degrees`. |
| Fork/spoon orientation | `degrees(atan2(abs(local_y_axis_world_x), abs(local_y_axis_world_y))) <= 20`; direction reversal of the long axis is equivalent. |
| Placement release/support | No qualifying arm touch and qualifying `table_top` support. |
| Placement dwell | All relevant placement predicates continuously observed true for `1.0 s`. Goals are recomputed; they are not permanently latched. |
| Object loss | Body-center world height strictly `< 0.50 m` adds a persistent object-loss violation. |

| Object | Goal center XY (m) | Inclusive body-center height range (m) |
| --- | --- | --- |
| Plate | `(0.05, 0.00)` | `[0.780, 0.790]` |
| Fork | `(-0.15, 0.00)` | `[0.780, 0.792]` |
| Spoon | `(0.25, 0.00)` | `[0.780, 0.792]` |
| Mug | `(0.25, 0.20)` | `[0.810, 0.820]` |

The evaluator first records spoon/fork drawer provenance using the inherited
world-frame center offsets `abs(dx) < 0.14`, `abs(dy) < 0.125`, and inclusive
`0.005 <= dz <= 0.09 m`. Later, unsupported complete grasp of such an utensil
latches its retrieval. This legacy initial-source envelope is not the
narrower current B3 source predicate described below. Full physical success
requires: drawer dwell; all four placement dwells; completed handoff history;
arm-A drawer-contact provenance; both utensil retrieval histories; both
geometry flags; and no accumulated violation.
[Initial provenance](../../src/mise/evaluation.py#L170),
[retrieval and final conjunction](../../src/mise/evaluation.py#L214).

Episode success in the Experiment-A harness additionally requires controller
completion, no controller failure, and no direct-write violation. The frozen
contrast runner also excludes runner exceptions. Unknown/missing episodes
are not scored as unsuccessful observed episodes by these equations.
[A outcome](../../scripts/useful_veto_harness.py#L179),
[contrast outcome](../../scripts/run_vla_closed_loop_contrast.py#L197).

## 5. Handoff history state machine and sampling rules

The initial phase is `awaiting_A`; the certificate is initially false.
While uncertified, any qualifying non-arm support resets the phase to
`awaiting_A` and clears the B-retention dwell. Otherwise:

1. An A-only two-jaw grasp moves `awaiting_A` to `A_holds`.
2. A subsequent complete A+B grasp moves `A_holds` to `both_hold`.
   A contact state other than A-only or A+B resets it to `awaiting_A`.
3. In `both_hold` or `B_retains`, B-only complete grasp enters/remains in
   `B_retains`; `1.0 s` of observed B-only unsupported retention certifies
   the handoff. A+B clears that retention dwell; any other grasp set
   resets phase and dwell.
4. Once certified, `_update_handoff` returns immediately: later release,
   support, or grasp loss does not revoke the historical certificate.

The first A-only and shared-grasp phases require an observed sample each,
not a separately configured minimum dwell. “B-only” refers to the complete
two-jaw grasp set; it does **not** exclude an incidental one-jaw A touch.
[State machine](../../src/mise/evaluation.py#L233),
[complete-grasp aggregation](../../src/mise/evaluation.py#L299).

All dwell checks use simulator timestamps and a `1e-9 s` comparison tolerance.
A false predicate clears its dwell. A sample gap strictly greater than
`0.10 + 1e-9 s` clears all current dwell starts and resets the handoff phase,
but does **not** clear an already latched handoff certificate. Backward
simulator time adds `simulator_reset`, clears dwell and handoff phase, and
explicitly clears the handoff certificate. Nonfinite time raises an error.
There is no interpolation proving a predicate through unobserved gaps.
Equal timestamps are not rejected, but cannot advance a dwell.
[Timing logic](../../src/mise/evaluation.py#L159).

## 6. Exact Experiment-A boundary validity, not assignment truth

The read-only `prerequisite_state` never calls evaluator `update` itself.
No cached snapshot yields `indeterminate/no_evaluator_history`; a last
evaluator timestamp unequal to current simulator time yields
`indeterminate/stale_evaluator_snapshot`. Otherwise it rereads current
contacts and geometry together with the current cached evaluator history.
[Scorer](../../scripts/useful_veto_harness.py#L300).

Both B3 and B5 require current drawer opening, drawer dwell, plate and mug
goal dwell, geometry certification, and no recorded violations. These
task-wide preservation predicates are not newly invented DAG edges.

B3 additionally requires the spoon center in drawer-local coordinates to
satisfy `abs(x) < drawer_bottom.size[0] = 0.14 m`,
`abs(y) < drawer_bottom.size[1] = 0.070 m`, and
`0.005 <= z <= 0.09 m`; a qualifying support contact with a geom whose name
begins `drawer_`, `spoon_rack_`, or `fork_rack_` and whose body is exactly the
drawer; and no qualifying arm contact. This is a current-source eligibility
proxy, not full utensil containment or a future grasp-success guarantee.
The implementation uses drawer rotation to form the local frame, unlike the
legacy initial-source envelope. Its immediate target predicate is current
drawer opening. [Geometry/support code](../../scripts/useful_veto_harness.py#L308).

B5 additionally requires the latched handoff certificate and the **current**
spoon complete-grasp set exactly `{'B'}` with no qualifying non-arm support.
Its immediate target is that current unsupported B-only grasp, not merely
the historical certificate. [B5 conjunction](../../scripts/useful_veto_harness.py#L328).

`valid` requires every predicate true. A nonempty failed-predicate set
contained entirely in `{drawer_dwell, historical_handoff}` is
`history_only_invalid`. Other failures are initially
`invalid_unstratified`. Post-intervention classification then compares the
actual pre/post failed-predicate sets: preserve valid/history-only;
`invalid_preexisting` if all post failures were already present;
`invalid_mixed` if any failure lies outside the boundary's target-related
set; otherwise `invalid_target_loss`. B3's target-related set includes
drawer opening and dwell; B5's includes only current unsupported B-only
grasp. Plate/mug false dwell is deliberately not automatically decomposed
into historical versus instantaneous fault. Indeterminate stays
indeterminate. Assignment labels and downstream outcomes are not inputs to
this logic. [Classifier](../../scripts/useful_veto_harness.py#L347).

The B3 camera comparator separately checks observed handle displacement
`>= 0.144 m`, returning rejection when localization is unavailable. It does
not establish every conjunction above, and it is not the privileged truth
scorer. [Comparator](../../scripts/useful_veto_harness.py#L377).

## 7. Control / physics synchronization and timeout semantics

The control step adds 500 credits and takes `divmod(credit, 30)`, producing
16/17/17 physics substeps from a zero credit. Each substep is `0.002 s`, so
individual control intervals are `0.032` or `0.034 s`, averaging `1/30 s`;
do not claim every control interval is exactly `1/30 s`. Thirty control
ticks integrate 500 physics steps. The 30-, 15-, and 45-tick intervention
blocks are multiples of three and therefore integrate nominally 1.0, 0.5,
and 1.5 s, respectively, from a preserved reachable accumulator state.
Explicit `frames=` can override substep count in the generic environment,
but the frozen study calls do not use it.
[Synchronization](../../src/mise/sim.py#L82).

Each study control tick applies the action, advances physics, increments
the existing control-step count, and updates the evaluator. Rendering,
authorization, or wall-time pauses do not advance simulator time. Source
snapshots preserve `_physics_credit`, controller history, evaluator dwell,
RNG state, simulator state, and elapsed counters. Restore does not perform
`mj_forward`, an evaluator update, rendering, or a fresh environment reset.
Branch interventions increment the inherited budget; no new episode timer
or control budget starts at the branch.
[Normal stepping](../../scripts/useful_veto_harness.py#L155),
[preserved state](../../scripts/useful_veto_harness.py#L84),
[study restore](../../scripts/useful_veto_study_harness.py#L203),
[intervention stepping](../../scripts/useful_veto_harness.py#L402).

There are separate time/budget mechanisms:

| Mechanism | Exact rule and meaning |
| --- | --- |
| Independent evaluator timeout | Violation when `data.time - first_evaluator_update_time > 180.0 s`; equality is not timeout. This latches a failed certification, not a wall-time kill or direct stop command. [Evaluator](../../src/mise/evaluation.py#L166). |
| Controller skill deadline | Failure when `data.time - _step_started > active_step.timeout_s`. Registered rule-plan deadlines: spoon pick-place 45 s; fork pick-place 55 s; other skills 30 s. Recovery eligibility also respects remaining skill time. [Planner](../../src/mise/planner.py#L151), [deadline](../../src/mise/full_task.py#L722). |
| Research control budget | Absolute maximum 7,500 control steps in the A harness, shared by source prefix/intervention/continuation; nominally 250 simulation seconds of control stepping, distinct from evaluator 180 s. [Harness](../../scripts/useful_veto_harness.py#L155). |
| Wall time | `time.monotonic()` records operational durations; it does not determine physical truth. The historical recovery parent polls `worker.wait(timeout=.25)` repeatedly: `.25` is a poll wait, not a whole-worker scientific timeout. [Parent](../../scripts/run_useful_veto_recovery_source.py#L102). |

Environment initialization performs 300 physics settling steps before the
controller/evaluator are constructed; raw `simulation_seconds = data.time`
therefore differs from evaluator `elapsed_s`, whose origin is the first
evaluator update. Neither should silently be substituted for the other.
[Initialization](../../src/mise/full_task.py#L78),
[elapsed origin](../../src/mise/evaluation.py#L170).

## 8. Direct-write audit and deliberate-disturbance exception

The Experiment-A harness compares complete `mjSTATE_INTEGRATION` arrays by
exact equality immediately before/after each controller `advance()`, also
on an authorization pause. A discrepancy raises a direct-write integrity
error. The comparison is around the controller call, not around a physics
step, and is not a proof about every field of the simulator model or all
possible callbacks. The normal `env.step()` writes actuator targets and
runs physics after that check. Initial scene randomization, documented
snapshot restoration, and physical stepping are outside this controller-only
guard. [Audit](../../scripts/useful_veto_harness.py#L155),
[state specification](../../scripts/useful_veto_harness.py#L32).

The separate historical contrast runner checks the free-object `qpos`
positions/quaternions of plate, fork, spoon, and mug around `advance()`.
It must **not** be retrospectively described as the stronger complete
integration-state audit. It excludes observed direct writes and runner
exceptions from success. [Contrast audit](../../scripts/run_vla_closed_loop_contrast.py#L163).

Experiment A deliberately applies the documented drawer generalized force
or substituted B-gripper actuator target **outside** the controller-only
audit window. This is a registered research disturbance exception, not an
undetected controller action and not authority to teleport objects or edit
labels/certificates. `intervene()`:

- requires an untouched paused boundary and no prepared segments;
- copies actual saved actuator targets and verifies equality with the
  controller motion program;
- rejects any preexisting `qfrc_applied` or `xfrc_applied` force;
- changes only the declared generalized drawer force or index-11 absolute
  target while advancing ordinary dynamics;
- updates the evaluator every control tick and records per-tick time,
  integration digest, drawer opening, held-by state, and handoff certificate;
- zeros the drawer force afterward and reports force-reset and unchanged
  controller-motion-action checks;
- is followed by collector assertions of the exact force, timing, and
  action-vector contract.

The source contains no qpos/qvel teleport or evaluator/certificate edit
inside this intervention. B5's last target remains open at the boundary;
there is no artificial restoration of the original actuator target before
scoring. Its controller action history remains the saved history.
[Intervention](../../scripts/useful_veto_harness.py#L386),
[assertions](../../scripts/collect_useful_veto_study.py#L44).

## 9. Known limits, UNKNOWN details, and future validation gates

| Item | Audit disposition |
| --- | --- |
| Contact threshold, aggregation, geometry, dwell, timeout, clocks | Recovered exactly above from committed code/configuration. No numerical threshold was guessed. |
| Absolute B5 target | Author-corrected wording now matches the frozen code. This document does not alter the scientific intervention. |
| Contact threshold's physical calibration / SI validation | **UNKNOWN / NOT PROVIDED** beyond the frozen protocol's N convention and simulation units; no real-force calibration or sensitivity validation is established by this static extraction. |
| Ground-truth visibility from a single image | **UNKNOWN at individual future states.** Contact/history truth cannot be turned into a visual-observability label merely from disturbance assignment. Category annotation and adjudication rules must be frozen separately. |
| Short contact events between evaluator updates | **UNOBSERVED** by the 30-Hz evaluator despite 500-Hz physics. No substep-integrated contact certificate exists in this implementation. |
| Contact logs' reconstructability | The scorer saves contact geom names, grasp/support flags, and failed predicates; the intervention trace does not save every normal-force magnitude at every physics substep. Do not claim a complete raw contact-force history exists in all archived records. |
| Gap after an already certified handoff | Code retains the historical certificate across a forward sampling gap; this exact behavior must be disclosed, not silently strengthened. |
| Complete object containment, grasp force closure, load-bearing direction | **NOT IMPLEMENTED**, rather than unspecified numerical thresholds. The center/support proxies above are the actual evaluated quantities. |
| Future D runtime integrity | **NOT YET VALIDATED.** An immutable D-specific adapter must preserve the above clocks, branch identity, scorer, controller, and exception boundary; A's seed-gated adapter must not be repurposed by mutating its allowlist. |
| New D technical worker deadline | **NOT FROZEN HERE.** A future operational bound must distinguish technical missingness from physical timeout and cannot rewrite the frozen 180-s/skill/budget definitions. |

Before separately authorized D collection, freeze the new adapter and
provenance schema, verify that all source/scene/config bytes match their
declared hashes, test missingness/accounting and split logic purely, and
obtain author approval for any scientific snapshot-equivalence or simulator
commissioning run. No such scientific commissioning is authorized by this
document. Future D3 must log current validity, decision, branch stop/continue,
observed continuation outcome, recovery counts, control steps, simulator and
wall time, and termination reason separately; rejected branches cannot be
assigned invented later physical success.

## 10. Source fingerprints

Working-tree bytes were unchanged from the committed baseline for all files
below. SHA-256 values provide exact reproducibility anchors; they are not
experimental observations.

| File | SHA-256 |
| --- | --- |
| `src/mise/evaluation.py` | `58bce5f644d24eaedf93ea3753410d3439c8ada47c6b5c00088abe39a7bd1d4b` |
| `configs/full_evaluator.yaml` | `1e285348fed15448a7a198da37e3b2690f0b21e2592325a57c91fe6f081de628` |
| `src/mise/full_task.py` | `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7` |
| `src/mise/sim.py` | `c0a3fcfade98f0081811207104d6db3ed636a6244a8e761d409640aab07486d3` |
| `scripts/useful_veto_harness.py` | `766fd390bc81c6bad7c48473a87a9bd3a0552d649f5177d5cb5e5a4bec89172e` |
| `scripts/collect_useful_veto_study.py` | `40c7f408bff951cecd002057abc189a926caf1ecb76deae2834a0fbfd60a3f4a` |
| `scripts/useful_veto_study_harness.py` | `a7096250cd0c4ab31fab5b8231ef9590ef44a35551b31215319a17379295ede7` |
| `assets/generated/mise_full_task.xml` | `311bc6e15851ac025edbf17e6ff4cb38923126ba95449822acb743fe38622a91` |
| `eval/research/useful_veto_protocol_final.yaml` | `71573f574c54c526e21cabd07b7dcb5b522a4edc90f9a4ea9a256903cf86022f` |
