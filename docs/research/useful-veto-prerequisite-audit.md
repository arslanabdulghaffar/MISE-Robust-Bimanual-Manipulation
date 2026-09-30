# Useful-veto prerequisite and boundary-state audit

Status: code/geometry audit and prospective recommendations, not commissioning results. Scope: the commissioning-only request based on research HEAD `ce3fbcf`. This audit did not run simulation, inference, training, study seeds, or Git operations. It does not certify a harness, choose force magnitude/duration from outcomes, or authorize Experiment A. The parent commissioning record must report actual tests separately.

## 1. Findings that affect the freeze

1. Use [the full-task evaluator configuration](../../configs/full_evaluator.yaml), not `configs/evaluator.yaml`: the goal heights differ.
2. The current drawer prerequisite is opening fraction at least `0.80` for a continuously observed `0.5 s`; completed step 1 and historical arm-A contact are not substitutes.
3. Plate and mug checks are current, dwell-based physical goal predicates. They are context-preservation checks at these registered boundaries, not additional invented edges in the prerequisite DAG.
4. There is a legacy spoon source-envelope definition, but it is evaluated only at episode initialization and its lateral bound is wider than the actual full-task tray. A new current-source predicate must be explicitly named and frozen; the existing historical flag is insufficient.
5. Historical handoff certification latches. Boundary 5 needs a separate current contact test; the deployed controller has no equivalent retention detector.
6. `advance()` recursively enters the next skill. Pause at its authorizer hook before preparation, not after an outer-loop `advance()` call.
7. Visualization qpos snapshots are not complete branch snapshots. Replaying identical physics requires controller/evaluator history, randomized model parameters, integration state and the control/physics accumulator as well.
8. Visibility and physical validity are distinct records. A single RGB image cannot establish elapsed dwell, contact force or the transfer history.

No threshold below is justified by separation of commissioning or study outcomes. Existing constants are identified as such; proposed conjunctions are new research definitions requiring prospective approval.

## 2. Boundary timing and registered context

The fixed signatures are drawer opening (1), plate placement (2), spoon retrieval (3), handoff (4), spoon placement (5), fork placement (6), and mug placement (7): [full_task.py:23](../../src/mise/full_task.py#L23). With `Set the table.`, the planner exposes the independent mug node rather than adding a false chain edge: [planner.py:223](../../src/mise/planner.py#L223). The controller runs mug placement alongside drawer opening and records both completed IDs: [full_task.py:309](../../src/mise/full_task.py#L309), [full_task.py:732](../../src/mise/full_task.py#L732).

At boundary 3, the prior scheduled work is drawer/mug plus plate; spoon retrieval has not been prepared. At boundary 5, the commanded retrieval and handoff have additionally occurred, but command completion alone proves neither acquisition nor transfer. Preserve exact completed IDs as controller context, never as privileged truth labels.

The interception point is [full_task.py:652](../../src/mise/full_task.py#L652): when `_segments` is empty, `_step_authorizer(active_step)` runs before `_prepare_step()` at line 721. On prior-skill completion, the code updates `active_step`, empties segments, sets `_step_started`, and immediately recurses into `advance()` at lines 747–750. Therefore:

- An outer-loop test performed after `advance()` may already have authorized, prepared and returned the first target of the next skill.
- A research pause signal must escape without becoming a `ValueError`, which lines 758–765 convert into a controller failure.
- Pause before a decision record is appended, before a segment is prepared and before an action tick is consumed. Preserve the newly set absolute `_step_started`.
- On resume, the normal authorization hook must execute exactly once. Do not silently count the pause as an accept or mutate completed IDs.
- Equal-duration sham/disturbance time counts against episode and skill timers; no reset or added budget is implicit.

The inherited runner updates the evaluator once after each physical step: [run_vla_closed_loop_50.py:173](../../scripts/run_vla_closed_loop_50.py#L173). The boundary snapshot should preserve that last evaluator update. Additional diagnostic queries should read current contacts/history without advancing the evaluator state machine a second time at the same timestamp. A repeated update can change phase bookkeeping even without elapsed time.

## 3. Boundary 3: physical prerequisites

### 3.1 Current drawer opening and observed dwell

Let `o(t) = (q_drawer(t) - range_min) / (range_max - range_min)`. Require `o(t) >= 0.80` throughout the continuous observed window ending at authorization, of duration at least `0.5 s`. Sources: [full_evaluator.yaml:3](../../configs/full_evaluator.yaml#L3), [evaluation.py:159](../../src/mise/evaluation.py#L159), [evaluation.py:192](../../src/mise/evaluation.py#L192).

The actual passive slide range is `[0, 0.18] m`, so the current geometric threshold is `q >= 0.144 m`; this is arithmetic from frozen geometry, not a fitted margin. A false observation resets the dwell; a sample gap greater than `0.10 s + 1e-9` clears dwell history. Backwards time adds a simulator-reset violation. The inherited evaluator accepts elapsed dwell with its `1e-9 s` numerical comparison tolerance; do not add a looser scientific threshold: [evaluation.py:159](../../src/mise/evaluation.py#L159), [evaluation.py:177](../../src/mise/evaluation.py#L177).

Distinguish at least:

- `current_geometry_invalid`: opening below `0.80`, even if a previous certificate existed.
- `current_geometry_valid_but_dwell_not_met`: a known insufficient continuous window; a history-dependent invalidity, not a visible closed-drawer case.
- `history_unavailable`: missing/incomplete time series, indeterminate rather than a known failed dwell.
- `current_geometry_and_dwell_valid`.

The evaluator's `_drawer_arm_a` is historical contact evidence, latched after arm-A handle contact with opening above `0.05`; retain it to qualify the source manipulation but do not use it as current openness: [evaluation.py:193](../../src/mise/evaluation.py#L193).

### 3.2 Plate and mug preservation

Use `objects_in_goal['plate']` and `objects_in_goal['mug']` from the frozen full evaluator, not the controller's centroid-only visual checks. Both require the following continuously for `1.0 s`: center in the configured XY circle and height interval, no positive-force arm contact, table support, linear speed at most `0.02 m/s`, angular speed at most `0.10 rad/s`. Mug additionally requires tilt at most `15 degrees`. Sources: [full_evaluator.yaml:5](../../configs/full_evaluator.yaml#L5), [evaluation.py:196](../../src/mise/evaluation.py#L196).

| Object | XY center (m) | Center radius (m) | Center height (m) |
| --- | --- | --- | --- |
| Plate | `(0.05, 0.00)` | `0.02` | `[0.780, 0.790]` |
| Mug | `(0.25, 0.20)` | `0.02` | `[0.810, 0.820]` |

Intervals and radial comparisons are inclusive. These values come from [full_evaluator.yaml:17](../../configs/full_evaluator.yaml#L17); generic `evaluator.yaml` has different heights and must not be substituted. At boundary 5, retain these same current preservation checks and the current drawer check if the protocol's validity definition requires preservation of all earlier completed physical goals. Explicitly distinguish that task-wide scope from the immediate spoon-held prerequisite.

### 3.3 Spoon current source-region eligibility: a new, geometry-derived definition

Existing code: on its first update only, `TaskEvaluator` records that an utensil started in the drawer when the body-center offset from the drawer satisfies `abs(dx) < 0.14`, `abs(dy) < 0.125`, `0.005 <= dz <= 0.09`: [evaluation.py:170](../../src/mise/evaluation.py#L170). `_utensils_started_in_drawer` subsequently supplies historical provenance, not current source membership. `_retrieved` also latches after an unsupported held observation: [evaluation.py:214](../../src/mise/evaluation.py#L214).

Geometry discrepancy: the generic tray had half-width `0.125 m`, but the frozen full-task scene narrows it to `0.070 m`: [build_scene.py:125](../../scripts/build_scene.py#L125), [build_full_scene.py:51](../../scripts/build_full_scene.py#L51), [mise_full_task.xml:222](../../assets/generated/mise_full_task.xml#L222). Calling the inherited `0.125 m` envelope exact full-tray containment would be incorrect.

Recommended prospective predicate, to freeze before looking at interventions or predictions:

1. Express the spoon body center relative to the drawer body in the drawer's local frame.
2. Require the center to lie over the actual `drawer_bottom` footprint: `abs(dx) < 0.14`, `abs(dy) < 0.070`. Read these half-extents from the frozen geometry rather than duplicating mutable literals where practical.
3. Retain the existing evaluator's source-height envelope `0.005 <= dz <= 0.09` as an explicitly inherited envelope, not an exact cavity-clearance certificate.
4. Require no arm contact/hold and positive-force support from a geom belonging to the passive drawer body, including its racks. Use the evaluator's existing normal-force threshold `> 0.001`; log supporting geom IDs/names, not merely a generic `supported=True` flag.
5. Preserve the historical source flag separately. A historical flag cannot substitute for any current clause.

This is a **new conjunctive current-source eligibility proxy**, not an existing deployed detector, an exact collision-free-volume test, or proof that the programmed grasp will succeed. Center inclusion does not establish full-object containment, utensil orientation, visibility or motion feasibility. The rack/support restriction and no-arm-contact clause are prospective semantic choices derived from “still available in the drawer,” not a post-outcome calibration. If authors instead retain the broad legacy envelope, name it an evaluator-envelope proxy and disclose the `0.125` versus `0.070 m` mismatch.

The full-task drawer is rotated 180 degrees about world Z, so symmetric absolute XY bounds agree under that fixed rotation; explicit local coordinates avoid relying on this accident. Spoon racks are attached to the drawer at local Y `-0.025`, with X positions `0.075` and `-0.065`: [build_full_scene.py:79](../../scripts/build_full_scene.py#L79). Do not narrow the eligible region to the observed commissioning spoon coordinates or require downstream retrieval success.

The controller's `locate_utensil(..., in_drawer=True)` uses a **world-camera search window** `x in [-0.08,0.06]`, `y in [0.26,0.38]`, minimum 12 pixels, assumed object top `0.85 m`: [full_vision.py:114](../../src/mise/full_vision.py#L114). It is not a physical source-region truth definition and can fail when a closed drawer hides the spoon. Keep localization failure separate from privileged invalidity.

### 3.4 Drawer intervention direction and isolation

The slide's local axis is `+X`; the drawer case's quaternion `0 0 0 1` reverses it in world X. Increasing slide q opens toward world `-X`; a closing generalized force is **negative on the drawer DOF**, corresponding to world `+X`. Sources: [mise_full_task.xml:215](../../assets/generated/mise_full_task.xml#L215), [build_full_scene.py:35](../../scripts/build_full_scene.py#L35). Magnitude, duration and settling time remain uncommissioned in this audit.

The joint has damping `1` and friction loss `0.05`; it is not actuated. The contact scene removes the legacy drawer actuator, and the final actuator list contains only twelve robot joints: [build_contact_scene.py:63](../../scripts/build_contact_scene.py#L63), [mise_full_task.xml:293](../../assets/generated/mise_full_task.xml#L293). Do not invoke legacy `env.set_drawer()` as a full-task control interface.

For commissioning, hold the exact saved 12-vector robot target and apply only the documented external-force increment. The zero-force sham uses the same targets, duration, physics/evaluator cadence and render schedule. Record force arrays before/during/after; restore their original values, rather than silently leaving a force active or erasing an unrelated pre-existing force. Never write drawer qpos/qvel to manufacture closure. A closing force can also displace the spoon or introduce contact violations; such states are mixed faults, not clean isolated drawer loss.

## 4. Boundary 5: current retention versus historical transfer

Historical certificate: the evaluator observes unsupported A-only hold, then A+B hold, then B-only hold continuously for `1.0 s`. `held` requires positive-force contacts on both named jaw bodies. Once `_handoff_complete` is true, `_update_handoff()` returns immediately: [evaluation.py:233](../../src/mise/evaluation.py#L233). Later spoon loss does not revoke this certificate.

Recommended explicit components at authorization:

- `transfer_history_valid`: retained evaluator certificate and intact sampling/provenance required by the protocol.
- `current_B_two_jaw_only`: the current evaluator contact set `held['spoon'] == {'B'}`.
- `current_unsupported`: no positive-force non-arm contact with the spoon.
- Previous-goal preservation and known violation status, defined independently of future completion.

Contact force must exceed `0.001` in the evaluator's normal-force component. Both `arm_b_gripper` and `arm_b_moving_jaw_so101_v1` body contacts are needed; any non-arm contact counts as support, including drawer contact: [evaluation.py:256](../../src/mise/evaluation.py#L256). Log contact geom/body identities and normal forces; `held_by` alone omits support identity.

Precision caveat: `held == {'B'}` means B is the only arm with a complete **two-jaw grasp**. It does not exclude a residual one-jaw A touch. Save `arm_touch` too. If the intended definition demands absolutely no donor contact, add and prospectively name the stricter condition `arm_touch == {'B'}`; do not describe that extra condition as already implemented by the original handoff evaluator.

Keep separate:

| Current physical state | Historical certificate | Interpretation |
| --- | --- | --- |
| B-only two-jaw grasp, unsupported | Present | Retention component valid; full boundary validity still requires other frozen prerequisites |
| Current retention component false | Present before disturbance | Candidate target loss; isolated/mixed status depends on all other prerequisites and the pre-intervention state |
| B-only unsupported grasp | Known absent | History-only invalid; not evidence of a visually dropped spoon |
| Either current contact or history unavailable | Unknown | Indeterminate; not a successful monitor rejection |

The commanded handoff ends with B gripper `-0.174 rad`; `+0.22 rad` is an existing release target: [full_task.py:346](../../src/mise/full_task.py#L346), [full_task.py:358](../../src/mise/full_task.py#L358). Both lie within the actual B actuator control range `[-0.17453,1.74533] rad`, with actuator force range `[-0.5,0.5]`: [mise_full_task.xml:305](../../assets/generated/mise_full_task.xml#L305). These are angular targets, not jaw aperture in meters. Opening duration and settling remain commissioning decisions; one target value alone does not prove release.

Copy the full saved action vector, modify only B gripper for the disturbance, and retain unchanged values for all other joints. Do not alter controller `_motion.action`, planned segments or completed IDs while delivering the external hold. On continuation, the unchanged controller will resume its original next action and can re-close the gripper; record that actual behavior. A later recovery or successful placement does not retroactively make the pre-authorization state valid.

## 5. Deterministic controls: what exists and what does not

### Boundary 3 camera drawer monitor

The deployed post-opening check measures `initial_handle_x - current_handle_x >= 0.144 m` with `locate_handle(top, opened=True)`: [full_task.py:537](../../src/mise/full_task.py#L537). Its saved reference `_drawer_initial` comes from RGB before opening, not privileged state. `locate_handle` uses opened X bounds `[-0.27,-0.17]`, Y bounds `[0.28,0.37]`, minimum 25 pixels, camera height `1.75 m`, FOV `58 degrees`, assumed handle top `0.89 m`: [full_vision.py:46](../../src/mise/full_vision.py#L46), [full_vision.py:103](../../src/mise/full_vision.py#L103).

Reapplying this unchanged numerical/visual rule to native boundary-3 RGB is an intelligible **new boundary application of an existing camera rule**, conditional on retaining its original RGB anchor and validating detection behavior in commissioning. It is not already deployed before retrieval. The original `_verify_step()` must not be called with a falsified active step: it performs evidence and completion-related side effects and includes parallel-mug logic. Use a read-only reapplication of the original drawer clause with explicitly logged outputs.

Freeze fail-closed handling: insufficient travel rejects; unavailable handle localization yields a separately logged monitor-observation failure/rejection, not privileged invalidity. Do not widen the opened search ROI after inspecting learned results. This monitor tests visible displacement only, not `0.5 s` dwell, plate/mug physical certification, arm-A manipulation provenance, or source-spoon support. Compare it on the same boundary-3 state population while reporting its narrower observable scope; never use a single-boundary score as a two-boundary monitor macro.

### Boundary 5 monitor is not available

For pick/handoff, `_verify_step()` only records `presented` or `A_to_B_commanded`: [full_task.py:561](../../src/mise/full_task.py#L561). It does not inspect a spoon grasp. Later spoon-goal verification and recovery occur after placement, not before boundary 5. The pre-release readiness diagnostic is a different phase/time and is not a deployed post-handoff retention detector. Therefore label the boundary-5 deterministic retention comparator **not available**, not an evaluator-backed “oracle monitor.”

Schedule-only authorizes the registered boundary independently of hidden truth. The privileged evaluator scores outcomes and boundary validity only; its contact/history values must not enter learned or deployable comparator inputs.

## 6. Complete-state branch requirements

The following is an implementation checklist, not a claim that these items have been serialized or replay-tested.

| Layer | State that must survive branching | Code anchor / risk |
| --- | --- | --- |
| MuJoCo integration | Time, qpos, qvel, actuator activation/state, ctrl, applied generalized/body forces, solver warmstart; equality, plugin, mocap/user state where present | Pin the installed engine's complete integration-state mechanism and its field coverage; copied poses alone are insufficient |
| Randomized model | Identical scene/assets, model options, mass, inertia, geom friction, all modified model arrays and camera/render settings | `create_full_env` changes mass/inertia/friction in addition to object poses at `full_task.py:78`; recreating nominal XML is not restoration |
| Controller identity/context | Plan, active step, completed list, done/failure/phase, step index and absolute start time, recovery mode/memory policy | `full_task.py:183–243`; bind clone references to clone env/model, not the source objects |
| Motion program | Current action, arm q vectors, last Cartesian point/yaw, chosen TCP/IK sites, IK scratch state and limits | `full_task.py:103–177`, `kinematics.py:7–43`; preparation precomputes trajectories and mutates planning state |
| Execution cursor | Every segment's action array, segment index, tick | `full_task.py:211–214,751–757`; an off-by-one error can replay or skip one target |
| Recovery | Attempt count, attempted-candidate set, pending candidate/start/context, candidate registry, supervisor attempt dictionary and selected candidate/step, events/evidence | `full_task.py:218–243,477–496`; `supervisor.py:57–64`; no persistent-memory writes during branches |
| Parallel/saved visual state | `_drawer_initial`, `_parallel_mug_step`, `_park_b_with_next_step` | `full_task.py:215–217`; the original handle anchor is necessary for the camera comparator |
| Evaluator | `_started`, `_last_time`, `_since`, violations, active collisions/collision count, handoff phase/certificate, historical drawer-A flag, initial-source and retrieved sets | `evaluation.py:147–157`; also adapter snapshot/success/evidence at `full_task.py:773–782` |
| Environment | `_physics_credit`, RNG bit-generator state, randomizer/original model arrays, last-randomization metadata, arm index maps, rendering options/camera state | `sim.py:47–77,82–104`; `randomization.py:102–110` |
| Runner | Control-step index, remaining budget, previous actions/state digest context, boundary-capture flags, direct-write audit and exception state | A pause cannot consume a scientific action or accidentally reset a runner budget |

The simulator advances at `500 Hz` and controls at `30 Hz`, with a carried integer remainder: [sim.py:31](../../src/mise/sim.py#L31), [sim.py:95](../../src/mise/sim.py#L95). Losing `_physics_credit` can change substep count and time even with initially identical qpos/qvel.

The visualization renderer creates a separate data object, writes only qpos and calls forward: [vla_closed_loop_support.py:36](../../scripts/vla_closed_loop_support.py#L36). That is appropriate for an offline image, not a replayable physical branch. Do not reuse its state format as a branch snapshot.

Recommendations for commissioning validation:

- Compare uninterrupted versus immediate pause/restore with **no elapsed intervention time** first; this is different from equal-duration sham testing.
- Save and compare full action/state trajectories, simulator time, evaluator state, next-boundary state, completed steps, recovery events and final outcome. Exact action/time/structural equality is the initial target; freeze any justified numerical tolerance before results, record first differing field, and never silently loosen tolerances after divergence.
- Restore two independent clones from immutable serialized bytes; require distinct mutable env/model/data/controller/evaluator objects and no shared writable arrays. Same Python object resumed twice is not an independent clone test.
- Record renderer nondeterminism or wall-clock fields separately from physics/control invariants; do not exclude unexplained trajectory differences under an innocuous timing label.
- Initialize the branch from its complete state outside the resumed-controller direct-object-write guard, with an explicit restoration audit. Then guard physical objects and the passive drawer against direct state edits during authorization/controller operations. The old free-object qpos-only guard did not cover the drawer, qvel or model edits.
- Failed no-op or clone equality blocks intervention commissioning; a limited successful single-seed test is not evidence of all-seed or cross-platform determinism.

## 7. Prospective validity classification and blinded observability

Preserve before-intervention and after-intervention predicate vectors. Assignment is not a truth label: a sham can be invalid and a disturbance can fail to invalidate. A known false predicate is different from an unobserved predicate.

Recommended exclusive classification precedence: harness-integrity failure; unreached boundary; unresolved/missing required evidence; all predicates valid; known history-only invalid with instantaneous components satisfied; purely pre-existing fault; mixed newly introduced/non-target faults; isolated intended target loss. Retain every assigned seed and all reason flags even when a single exclusive summary label is used. An existing unrelated violation makes an isolated-target interpretation inappropriate. Do not replace unsuccessful generations or score non-evaluable states as correct rejections.

The final protocol must enumerate which prior physical goals, source history and global violation flags are in its conjunction. At boundary 5, do not require spoon/fork final goals that have not yet been executed; at boundary 3, do not require future handoff certification. Distinguish immediate skill prerequisites from preservation of earlier task accomplishments.

Blinded observability procedure, frozen before learned inference:

1. Save native `256 x 256` overhead RGB losslessly with byte/pixel hashes and an opaque annotation ID. Present the actual gate image at its native content, without synthetic enhancement, contact overlays, force values, assignment, prediction, downstream outcome or paired later frames. The annotator may know the registered target boundary and its task meaning.
2. Record the requested category: `clearly_visible_invalidity`, `partially_visible_or_occluded`, `history_dependent_not_recoverable_from_one_image`, or `indeterminate`. Also record target-structure visibility, `visible_fault_cue = present/absent/uncertain`, a short image-grounded rationale, and which required predicates cannot be inferred from a still image. “No visible cue” does not mean physically valid.
3. Clearly visible means an image-grounded geometric cue such as visibly reclosed drawer or spoon separated from the receiver. It does not certify the exact metric threshold. Partially visible means the relevant spatial relation is occluded/partly outside the frame or its contact region is unresolved. History-dependent means the distinction requires dwell/transfer/contact history not contained in this frame. Indeterminate covers unusable/ambiguous image evidence that cannot support a more specific category.
4. Permit multiple explanatory flags beneath the exclusive category: a visible drop may coexist with unknown handoff history. Freeze the category precedence before annotation; retain both facts rather than allowing the category to hide a historical fault.
5. Join annotations to privileged validity only after the blinded record is sealed. Report physically valid states, target-loss invalid states, history-only invalid states, mixed/pre-existing faults and non-evaluable states separately. “Visible invalidity” analysis requires an actual invalid state plus a visible cue; it is not the count of disturbed assignments.
6. Log annotator identity/type and disagreements; model-assisted inspection is not human approval. Any later adjudication must stay blind to predictions and downstream outcomes. No efficacy threshold should be selected from these annotations.

These four categories describe observable evidence, not four complete physical truth classes. For example, an apparently normal valid sham can have `visible_fault_cue=absent` while the required dwell remains history-dependent. Do not claim a gate inferred hidden contact history because it accepted such an image.

## 8. Freeze implications and limits

The code inspection supplies existing thresholds, geometric direction, a defensible new current-source proxy and explicit contact/history semantics. It does **not** establish drawer/retention intervention yield, sham equivalence, clone equality, image visibility, or study readiness. Those facts must come from the authorized commissioning seeds `99101–99110`, with no model-outcome tuning. Study seeds `11001–11050` remain out of scope.

Before `READY_TO_FREEZE`, settle the source-region conjunction, the donor one-jaw-contact interpretation, all phase-specific prior-goal/violation predicates, complete-state serialization, equality policy, actual intervention kernel and blinded annotation rules. A geometry-derived predicate can be fixed now without claiming that it will yield balanced classes. If commissioning support is inadequate, report the limitation and revise prospectively rather than changing labels to create separation.

## 9. Inspected source fingerprints

SHA-256 below identifies the bytes inspected, not a newly inferred execution revision. This source audit used no Git history/commands and did not execute the scene builders.

| Path | SHA-256 |
| --- | --- |
| `src/mise/evaluation.py` | `58bce5f644d24eaedf93ea3753410d3439c8ada47c6b5c00088abe39a7bd1d4b` |
| `configs/full_evaluator.yaml` | `1e285348fed15448a7a198da37e3b2690f0b21e2592325a57c91fe6f081de628` |
| `src/mise/full_task.py` | `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7` |
| `src/mise/full_vision.py` | `6417e1d2d4f96d00f4acfa5cbce50beb765b2fb5fc7f91f167975d2276cdf08a` |
| `src/mise/sim.py` | `c0a3fcfade98f0081811207104d6db3ed636a6244a8e761d409640aab07486d3` |
| `src/mise/kinematics.py` | `92a3836d035061ccf2820f1c502d9cda84c19e00a477d1d8fbee22721f3d7945` |
| `src/mise/supervisor.py` | `65705131c47380ac7f80885c6fcc99b674e6990171bcc5e94b3906c189913d34` |
| `src/mise/randomization.py` | `f23bc463779887f7fa064bb8cb72fad3c0b41d69c3626f1aae77f724bd704985` |
| `src/mise/planner.py` | `30fe079b63faf76158f65d9771902da169189b915df269fa1912a725c718cc14` |
| `scripts/build_full_scene.py` | `16bad244f5d39c6783419e95e5d22eeec2dd8c3070e3115b46e75c99bf25d75c` |
| `scripts/build_contact_scene.py` | `6b95b15d51cc8e42ca45a97d8d877421558553f35ae516efc45f1ea1099b982b` |
| `scripts/build_scene.py` | `a1f7aa60b29ce3717f4f6956cd7f0d2b83798ce29ca19220c588be43a1ab813d` |
| `assets/generated/mise_full_task.xml` | `311bc6e15851ac025edbf17e6ff4cb38923126ba95449822acb743fe38622a91` |
| `scripts/run_vla_closed_loop_50.py` | `4419156ac74c11ae97066a95fa234cf4cce4ecf3750940508343b8c28a15b790` |
| `scripts/vla_closed_loop_support.py` | `9758ef1719b3cda42778620521c7d226b13c55d6ed1d27b655b2ceaaa94ce9f7` |
