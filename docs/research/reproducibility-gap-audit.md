# Reproducibility gap audit — revision planning only

Status: **DRAFT / no experiment authorization**. Audited repository base: `197c9683b9524186e460f618b81f9af82d739288`. No experiment, simulation, inference, training, artifact regeneration, or frozen-file modification was performed. This is an implementation/evidence audit, not certification of a robot or a new result. Paths and line numbers below refer to that base. SHA-256 bindings are in §7; source selectors identify existing records, not newly computed scientific outcomes.

## 1. Classification and immediate conclusions

IDs REP01–REP65 are local checklist identifiers, not reviewer IDs. The [authoritative review](independent-review-authoritative-items.md) is now available; this checklist primarily supports reviewer R1, with R2–R4 provenance and scope connections mapped separately in the [response memo](independent-review-revision-plan.md).

`COMPLETE` means the requested specification is recoverable for the stated, bounded implementation/study. It does **not** mean externally validated, universally safe, or historically proven for every study. `PARTIAL` means an implementation or record exists but an important specification, scope, or validation is absent. `MISSING` means the required evidence/implementation was not found in the inspected tracked sources. `HISTORICAL-PROVENANCE-LIMITED` means an old result cannot be bound to all requested run conditions; current code and first archive commits must not fill that gap by assumption.

The 65 items below comprise 45 COMPLETE, 13 PARTIAL, 3 MISSING and 4 HISTORICAL-PROVENANCE-LIMITED classifications. The strongest gaps are scientific, not merely formatting: current default recovery ranking is static; recovery success priors lack a bound empirical calibration dataset; existing classifier labels are active-controller-phase labels rather than physical-validity labels; no useful-veto experiment establishes detection of physically invalid states; the fixed test has only four represented and previously inspected trajectories. Newer protocols improve traceability without repairing these historical limitations.

## 2. Simulation and execution checklist

| ID | Required item | Status | Verified specification / gap and exact anchor |
| --- | --- | --- | --- |
| REP01 | MuJoCo version | PARTIAL | Phase4 raw `artifacts/research/vla_closed_loop_50.json:provenance.packages.mujoco` records `3.13.0`; this is a run record. `pyproject.toml:12` only requires `mujoco>=3.2.0`. Older recovery JSON lacks a software manifest: do not backfill its version. |
| REP02 | Physics timestep / integrator | COMPLETE | `scripts/build_scene.py:63`: 0.002 s, gravity `(0,0,-9.81)`, `implicitfast`; inherited by contact/full-scene builders. Current code specification, with executed source hashes in Phase4. |
| REP03 | Control frequency / substeps | COMPLETE | `src/mise/sim.py:31–33,95–104`: 30 Hz controls, 500 Hz physics, integer-credit alternating substeps; timestamps need not be exactly 1/30 s apart. |
| REP04 | Robot model / actuation | COMPLETE | `scripts/build_scene.py:60–98` imports the vendored SO-101 kinematic/mesh model; `scripts/build_full_scene.py:1–4,30–33` defines two arms and placements. Only twelve robot joints actuated; contact builder removes drawer drive (`scripts/build_contact_scene.py:63–66`). |
| REP05 | Gripper collision geometry / control | COMPLETE | `scripts/build_contact_scene.py:32–42`: finite box pads replace jaw collision hulls, pad sizes/poses and ±0.5 actuator force range explicit. Full-scene moving-pad quaternion and narrow TCP override at `scripts/build_full_scene.py:65–68`. This is simplified simulation geometry. |
| REP06 | External gripper / collision calibration | MISSING | No real-hardware or independent expert calibration certificate is bound to this scene. `configs/full_evaluator.yaml:1–2,14–15` enables scene-specific simulation certification, not a real-robot calibration claim. |
| REP07 | Camera geometry | COMPLETE | Overhead position `(0,0,1.75)` m: `scripts/build_contact_scene.py:58–59`; top field of view 58° inherited from `scripts/build_scene.py:107`. Wrist pose/orientation and 80° FOV at contact builder `43–53`. |
| REP08 | Camera resolution / renderer scope | COMPLETE | `src/mise/sim.py:33,122–126`: 256×256 RGB; collision group3 hidden for rendering only (`47–50`). Phase4 `provenance.render_backend= osmesa`. Publication boundary renders are separate evidence, not model input. |
| REP09 | Contact parameters | COMPLETE | Pad friction `2 .02 .002`, condim4, solref `.004 1`, solimp `.99 .99 .001`: contact builder `38–40`; drawer handle friction/condim at full builder `59–60`; object-specific friction retained in builders. Simulator defaults still require recorded MuJoCo version. |
| REP10 | RGB/world calibration | PARTIAL | `src/mise/full_vision.py:46–100` defines a fixed pinhole projection, camera height/FOV, object-top heights and calibrated color masks; `103–123` fixes regions/minimum pixels. No uncertainty model or independent calibration-error study was found. |
| REP11 | Nominal XY randomization / units | COMPLETE | Actual full-task constructor is `src/mise/full_task.py:78–100`: independent uniform offsets per XY component, plate/mug ±0.006 m; spoon/fork ±0.003 m. Do **not** substitute broad `configs/scene_randomization.yaml` ranges: this constructor disables that randomizer. |
| REP12 | Mass/friction randomization | COMPLETE | Full-task `87–95`: one shared mass/inertia multiplier uniform[0.97,1.03] and one shared object-friction multiplier uniform[0.95,1.05] per scene. Dimensionless multipliers; not per-object independent samples. |
| REP13 | Initialization / settling | COMPLETE | Full-task `80–99`: HOME joint/control initialization, randomization before rollout, forward call, then 300 physics steps (0.6 simulated seconds). Episode and evaluator clocks therefore have different origins. |
| REP14 | Severity intervention definition | COMPLETE | `scripts/research_robustness_severity.py:44–135`: same seed draws, XY bounds and mass/friction deviations from1 scaled jointly. This does not isolate any one physical factor. |
| REP15 | Scene validity / generalization envelope | PARTIAL | `FullSceneRandomization` at full-task `34–47` documents small variations, primitive shapes and fixed fiducials. Nominal full-task constructor does not provide a general reach/grasp feasibility proof or held-out shapes/textures. |
| REP16 | Exact environment dependency lock | PARTIAL | Phase4 raw `provenance` includes Python3.12.3, NumPy2.4.4, Torch2.14.0, torchvision0.29.0, Pillow12.2.0, MuJoCo3.13.0, OSMesa and platform; `pyproject.toml` is not a complete immutable environment lock. Earlier studies are less complete. |

## 3. Success, failure, and authority checklist

| ID | Required item | Status | Verified specification / gap and exact anchor |
| --- | --- | --- | --- |
| REP17 | Online drawer / plate / mug thresholds | COMPLETE | `src/mise/full_task.py:537–560,580–584`: drawer visual travel ≥0.144 m; plate/mug visual goal errors ≤0.02 m. Goal centroids are explicit. |
| REP18 | Online utensil thresholds | COMPLETE | Full-task `565–579`: spoon/fork XY error ≤0.025 m and unsigned axis error ≤20°; failed checks may invoke registered correction. These differ from independent physical placement thresholds. |
| REP19 | Online pick / handoff verification | PARTIAL | Full-task `561–564` records a commanded transition, not certified acquisition/transfer. The physical evaluator is deliberately separate. Do not label all completed controller steps physically verified. |
| REP20 | Independent placement regions | COMPLETE | `configs/full_evaluator.yaml:17–20`: radius0.02 m; centers plate(.05,0), fork(−.15,0), spoon(.25,0), mug(.25,.20); height bounds .780–.790/.780–.792/.780–.792/.810–.820 m. FullTaskEvaluator selects this config (`src/mise/full_task.py:768–781`), not `configs/evaluator.yaml`. |
| REP21 | Physical support and release | COMPLETE | `src/mise/evaluation.py:205–216,256–303`: inside region, no arm touch, table support; contacts must exert normal force >0.001 to count. Both jaw bodies must contact an object for a held-by-arm label. |
| REP22 | Stability / orientation | COMPLETE | Full config `4–9,13`: placement dwell1 s, speed≤0.02 m/s, angular speed≤0.10 rad/s, mug tilt≤15°, utensil axis≤20°; evaluator `183–211` resets dwell on gaps>0.10 s. |
| REP23 | Drawer contact provenance | COMPLETE | Evaluator `192–194,222–227`: normalized opening≥0.8 for0.5 s plus observed Arm-A drawer contact while opening>0.05; passive opening alone insufficient. |
| REP24 | Handoff certification | COMPLETE | Evaluator `233–254`: unsupported A-only→both→B-only retention for 1 s; support or lost contact breaks the sequence before certification. Once true, the certificate is latched: it does not certify current possession after a later loss. Simulation contact-history certificate, not an inference from an image. |
| REP25 | Forbidden collisions / losses | COMPLETE | Evaluator `212–223,256–303`: object height<0.50 m, inter-arm or disallowed non-gripper/environment contacts and accumulated violations prohibit full success. Exact contact rules are source-defined, not a comprehensive hardware safety guarantee. |
| REP26 | Episode / control-step timeouts | COMPLETE | Independent elapsed timeout180 s (`configs/full_evaluator.yaml:11`; evaluator `188–190`); runner control-step cap7500 (`scripts/evaluate_full_task.py:32`). Recovery supervisor separately uses absolute simulator time and180 s. Report these distinct clocks, not one interchangeable budget. |
| REP27 | Instruction timeout | COMPLETE | `src/mise/planner.py:151–162` assigns 55 s to fork pick/place, 45 s to spoon pick/place, 30 s otherwise; `89–101` validates explicit finite positive deadlines. Full-task `722–723` enforces active-step elapsed timeout. |
| REP28 | Unreached / missing endpoint handling | PARTIAL | Phase4/5 all-seed success includes failures and early gate stops. Historical handoff reach definitions differ: trace collection uses any `receiver_grasp` sample, dwell uses active handoff step; see companion readiness reconciliation. An unreached conditional diagnostic is not a negative physical grasp measurement. |
| REP29 | Direct object-write audit | PARTIAL | Phase4 runner `165–179` compares four free-object seven-qpos blocks around `controller.advance()`. It excludes passive drawer, object velocities, model parameters and other state; strengthen future audit scope, do not retroactively rename it a comprehensive write barrier. |
| REP30 | Model/controller/evaluator separation | COMPLETE | Full-task `648–721`: predicted phase authorizes the already selected deterministic successor or raises a failure; confidence is logged but does not control acceptance. `FullTaskEvaluator` reads privileged state separately. No VLA motor output or learned recovery. |
| REP31 | Physically valid/invalid gate labels | MISSING | Collector `scripts/collect_full_task_data.py:91–150` calls `advance`, observes current physical state, records active step, then executes returned action. Builder `scripts/build_vla_planner_dataset.py:179–198` uses that phase ID. There is no saved physical-validity label dataset or useful-veto evaluation for the classifier. |
| REP32 | Schedule-specific authorization | COMPLETE | Full-task `682–714`: accept expected phase or maximum completed ID in1..6 if nonempty; WAIT0 otherwise rejects. Node7 is excluded. This is a specialized six-call schedule with concurrent drawer/mug, not an arbitrary-DAG scheduler proof. |

## 4. Learning checklist

| ID | Required item | Status | Verified specification / gap and exact anchor |
| --- | --- | --- | --- |
| REP33 | Optimizer / full fine-tuning | COMPLETE | `scripts/train_vla_planner.py:508–524`: ImageNet-initialized model; AdamW over all model parameters, not a frozen visual encoder. |
| REP34 | Learning rate / weight decay / schedule | COMPLETE | Five-seed protocol `31–35`: 0.0002, 0.0001, cosine annealing over 12 epochs; script `517–531`. Per-run `training_provenance.json:provenance` records executed settings. |
| REP35 | Batch / epochs | COMPLETE | Protocol `35–36`: batch 128, 12 epochs. Fixed five runs; not five independent datasets. |
| REP36 | Checkpoint selection | COMPLETE | Protocol `43–45`: maximum validation macro recall, earliest strict improvement; script `736` onward. Test prohibited for checkpoint selection. Executed best epoch retained per checkpoint. |
| REP37 | Train-only loss weights | COMPLETE | Corrected script `534–607`: reciprocal train-only class counts, normalized by weight mean; expected counts[2794,880,760,1120,600,1068,1160]. Historical all-split weighting remains contaminated, not retroactively corrected. |
| REP38 | Augmentation / preprocessing | COMPLETE | Script `106–139`: RGB→bilinear128×128→float/255→ImageNet mean/std; no random augmentation. Protocol `51` explicit. |
| REP39 | Tokenizer / vocabulary / unknown | COMPLETE | `src/mise/learning/vla_planner.py:12–105`: fixed command-derived vocabulary, lowercase regex words, pad0/unknown1, truncate/pad24tokens. Out-of-vocabulary forms map to one unknown token; not general language coverage. |
| REP40 | Text order sensitivity | COMPLETE | Model `201–221`: masked mean of learned token embeddings then projection. No positional encoding; token-order permutations preserving the retained token multiset have identical text representation. |
| REP41 | Pretrained backbone / weight binding | COMPLETE | Model `133–154`: ResNet18 IMAGENET1K_V1; protocol `58–60` gives pretrained SHA and11,415,623parameters. Full fine-tuning means neither a foundation-model VLA nor a frozen-feature-only classifier. |
| REP42 | Randomness / determinism | COMPLETE | Script `436–454,569–575` and protocol `52–77`: Python/NumPy/Torch/CUDA seeds, worker generator, deterministic algorithms and cuBLAS workspace; recorded smoke hashes. Does not imply cross-platform bitwise equivalence. |
| REP43 | Split / example dependence | COMPLETE | `artifacts/research/vla_split_audit.json`; audit note `9–30`: represented 20 train / 5 validation / 4 test trajectories, three commands per image. Failed 62001 omitted from classifier examples. Exact identity split audit is not perceptual near-duplicate analysis. |
| REP44 | Pristine fixed-test generalization | HISTORICAL-PROVENANCE-LIMITED | Protocol `19–22` and `docs/research/vla-reproducibility-audit.md:41–54`: test previously inspected; historical checkpoint contaminated by global class counts. Repeated training does not restore a pristine test. |
| REP45 | Fresh holdout source coverage | PARTIAL | `artifacts/research/vla_fresh_holdout_five_seed.json` represents 24 of 25 attempted seeds 8001–8025; 8024 yielded no examples. Classifier metrics condition on represented trajectories; source collection failure must remain separate. |
| REP46 | Offline intervention provenance | PARTIAL | `eval/research/vla_ood_protocol.yaml`, per-condition predictions/hashes and aggregate identify the same 24 sources / 5 models / 25 conditions. Clean reuses canonical baseline metrics; original clean per-record predictions are not saved there. Never manufacture paired clean failure-ID sets from aggregate confusion counts. |
| REP47 | Training execution revision | COMPLETE | Example `artifacts/models/vla_planner_multiseed/seed_2026/training_provenance.json:provenance.training_implementation_git_commit_sha=34e00840cabb73c7402631ddbd66b32210e350fe`; corrected implementation commit in protocol is59403dc8. Both are meaningful but not synonymous. |

## 5. Recovery and readiness checklist

| ID | Required item | Status | Verified specification / gap and exact anchor |
| --- | --- | --- | --- |
| REP48 | Full recovery registry | COMPLETE | `src/mise/full_task.py:221–228`: direct B regrasp, cautious B regrasp, oriented A fork regrasp. Every future ordering arm must retain all three. |
| REP49 | Candidate feasibility / preservation | PARTIAL | `src/mise/supervisor.py:82–87` filters registered/feasible/preserves-constraints/preserves-goals flags, evidence_count>0, success≥.6, arm and time budget. Default flags are static true assertions; no online collision-free reachability or preservation proof. RGB localization/IK may still fail. |
| REP50 | Per-step attempt limit | COMPLETE | Supervisor `58–62,80–102`: max2 per step, consumed only when selected action begins. Full-task `517,605–607` excludes attempted candidates; fork has only one applicable registered candidate. Blind retry has a separate single-attempt path, not a matched ranking comparator. |
| REP51 | Episode budget | COMPLETE | Supervisor `58,72,87`: 180 s absolute env time, duration feasibility; full-task fork also checks active-step remaining time (`605–607`). Keep all guards identical in any C study. |
| REP52 | Direct / cautious motion parameterization | COMPLETE | Full-task `404–443`: RGB XY common grounding; cautious changes hover .90→.92 m, grasp .805→.802 m, close 1→1.5 s and durations. Full source specifies joint grip commands, fixed targets and stage times. Candidate identity is not just a name. |
| REP53 | Oriented fork correction | COMPLETE | Full-task `591–643`: RGB heading, orientation-selected yaw and eleven segments totaling 18 s; one A candidate. It must remain present in all C arms. |
| REP54 | Ranking formula / tie rule | COMPLETE | Supervisor `30–32,90`: minimize `(duration_s+extra_cost)/success_rate`, then higher success rate, then name. Default B costs14/.95=14.736842… and17/.9=18.888889…; A is sole candidate. This is fixed cost ordering conditional on eligibility. |
| REP55 | Genuinely state-varying default ranking | MISSING | Default `recovery_memory=None` at full-task `183–187,229–230`; Phase4 explicitly disables memory. Current direct-first fixed ordering equals default ranking after identical filtering. Dynamic RGB motion targets and available-candidate changes are not learned or state-conditioned ranking estimates. |
| REP56 | Validation success-estimate provenance | HISTORICAL-PROVENANCE-LIMITED | Registry stores priors .95/.90/1.0 with `evidence_count=1` for each. No bound candidate-specific trial denominator, successes/failures, calibration set or estimator justifies these as measured probabilities. Do not infer “95% validated” from a constant or use whole-task96/100 as that denominator. |
| REP57 | Duration / extra-cost units | PARTIAL | Program durations 14/16.5/18 s and source units explicit; cautious extra_cost 0.5 is seconds-equivalent in formula. Supervisor `26–27` says application-specific conversion should be declared; empirical provenance of that .5 conversion/penalty is not bound. |
| REP58 | Optional memory algorithm / provenance | PARTIAL | `src/mise/recovery_memory.py:92–111,138–160` gives exact-context posterior-like updates using prior strength2 and same-episode exclusions. This optional API is not enabled in primary evaluated controller; no primary-result claim of memory adaptation is supported. |
| REP59 | Historical candidate ablation isolation | HISTORICAL-PROVENANCE-LIMITED | `scripts/research_recovery_candidate_ablation.py:49–75` replaces entire registry with direct-only/cautious-only, removing A fork candidate too. `artifacts/research/recovery_candidate_ablation_100.json` lacks source hash map/run revision. It is not a ranking-only experiment. |
| REP60 | Readiness feature / units / population SD | COMPLETE | `eval/research/handoff_readiness_threshold.yaml:1–4`; `scripts/research_handoff_stability_dwell.py:100–137`: std of last10actual Arm-B gripper joint positions, NumPy default ddof0, radians; secure iff≤0.003489705660270892 rad. Not torque/contact sensing. |
| REP61 | Readiness sampling / duration | COMPLETE | Env 30 Hz plus dwell capture each previous executed control action (`235–253`). Ten sample locations span 9 intervals≈0.300 s, covering≈0.333 s of control cadence; not a 10 s window. Read-only timestamp audit finds adjacent .032/.034 s. |
| REP62 | Feature causally available before intervention | COMPLETE | Dwell `239–269`: capture previous receiver-grasp state, compute readiness before donor_release, then decide optional dwell. It is not computed after the dwell or from future certification. |
| REP63 | Threshold selection / confirmation | COMPLETE | Threshold YAML `6–28`: development balanced-accuracy maximization then no retuning in confirmation; point requirements sensitivity≥.60, specificity≥.90. These are not requirements on CI lower bounds. |
| REP64 | Readiness vs dwell population reconciliation | PARTIAL | Readiness confirmation 5001–5100 and dwell confirmation 7001–7100 are distinct seed populations. Separate reached counts/features/labels/interventions; see `docs/research/readiness-dwell-provenance-reconciliation.md` in this planning package. A common 93-reached denominator does not make trajectories identical. |
| REP65 | Run commit / first archive distinction | HISTORICAL-PROVENANCE-LIMITED | Recovery comparison embeds only controller/supervisor/evaluator-script hashes; candidate ablation none. Phase4 has `protocol_freeze` and full fingerprint. Current/base/first-archive commits are not interchangeable with executed revision; see master experiment index in this planning package. |

## 6. What can be repaired without new experiments

Documentation-only: identify the actual full-scene config; publish thresholds and clocks separately; explain active-phase labels and schedule-specific gate; replace “adaptive ranking” with fixed registered-cost selection for the evaluated default; disclose uncalibrated priors; bind hash/selector provenance; state model/trajectory dependence and source-failure exclusions. Use current optional-memory code only as an untested capability description.

Requires new implementation and subsequent explicit authorization: isolated selection-policy hook for C; physical-validity intervention harness for A; properly trained modality-restricted comparators; five-model closed-loop contrast B; independently validated paired-effect interval implementation. No current document authorizes these actions.

Not recoverable by rewriting: missing historical run software/command/commit bindings, pristine status of inspected test, candidate-prior calibration trials, unrecorded clean per-example predictions, and real-hardware calibration. Retain these as limits unless original contemporaneous records are supplied. Do not rerun to silently replace history.

Reviewer R3 additionally requires external inspectability. Private repository links and hashes are necessary provenance but do not themselves give an outside reviewer access. Before submission, the authors must approve either private reviewer access or a scoped review bundle with an index, checksums, dependency/configuration files, authorized source/results, and a claim-to-availability map. This phase authorizes a push only to the existing private research remote, not public release or changes to repository permissions. The response memo records which claims remain independently unreproducible even with access (notably historical ACT evaluated weights, unbound runtime revisions and unsupported AUC).

## 7. Frozen-source SHA-256 ledger

These are bindings to inspected bytes, not a claim that every old run used them. Revisions remain as stated above.

| Path | SHA-256 |
| --- | --- |
| `src/mise/full_task.py` | `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7` |
| `src/mise/supervisor.py` | `65705131c47380ac7f80885c6fcc99b674e6990171bcc5e94b3906c189913d34` |
| `src/mise/recovery_memory.py` | `7a9f47ca8457c26aeee75a9b589071feea23a01cbf96287bf2a938de3641f25b` |
| `src/mise/sim.py` | `c0a3fcfade98f0081811207104d6db3ed636a6244a8e761d409640aab07486d3` |
| `src/mise/evaluation.py` | `58bce5f644d24eaedf93ea3753410d3439c8ada47c6b5c00088abe39a7bd1d4b` |
| `src/mise/full_vision.py` | `6417e1d2d4f96d00f4acfa5cbce50beb765b2fb5fc7f91f167975d2276cdf08a` |
| `src/mise/planner.py` | `30fe079b63faf76158f65d9771902da169189b915df269fa1912a725c718cc14` |
| `src/mise/learning/vla_planner.py` | `1dc332e6bc077183fffe1a10fa1ef4144467a4ae66543f582e91c1dcc4e5c4e7` |
| `scripts/train_vla_planner.py` | `94747d39efe1edc4678eb6d7f3ce0b3531bd60e33754d391426719b8c15de4fa` |
| `scripts/build_scene.py` | `a1f7aa60b29ce3717f4f6956cd7f0d2b83798ce29ca19220c588be43a1ab813d` |
| `scripts/build_contact_scene.py` | `6b95b15d51cc8e42ca45a97d8d877421558553f35ae516efc45f1ea1099b982b` |
| `scripts/build_full_scene.py` | `16bad244f5d39c6783419e95e5d22eeec2dd8c3070e3115b46e75c99bf25d75c` |
| `configs/full_evaluator.yaml` | `1e285348fed15448a7a198da37e3b2690f0b21e2592325a57c91fe6f081de628` |
| `scripts/collect_full_task_data.py` | `55620b0335645005f7e0f12113b05f0bce829cf3e244fe1830556fcd9ccd4247` |
| `scripts/build_vla_planner_dataset.py` | `9f860000fcfaa89417811b319bc9d913c01e7733e703eab4a16ac049870795eb` |
| `scripts/evaluate_full_task.py` | `daaff764373066aa7dc33fa26cb7e0f8b1e27285cab8fd0c556a18b8fd410e0c` |
| `scripts/research_recovery_candidate_ablation.py` | `c0e1dbc7a518c7c8e40532c019939648cc424e8359fd0b995ec8af7f850b1a0e` |
| `scripts/research_robustness_severity.py` | `b0e8a1aafc31544ba830bc5e5c5320a4b945f70c635eedf8cc4d30f94eac4865` |
| `scripts/research_handoff_stability_dwell.py` | `7a9579e7bb0d81ffc73fbfa2939ccb078d04b717d58cb6286dd2906a0050c8a7` |
| `eval/research/handoff_readiness_threshold.yaml` | `b7a4b2fb1dfbf5e99111513360a2032650285f12809e9d2098d2f4d93bc65e50` |
| `eval/research/vla_reproducibility_five_seed_protocol.yaml` | `a4c6655eb315140a820a422489b3ade17583b8b66fc146a43fa57b6200e03a3f` |
| `pyproject.toml` | `176293ee2708ccb19285d90cacfd0ce38dea643318c1f34f543a977164e13871` |
| `artifacts/research/vla_split_audit.json` | `7fc03abdfc602e67f8736132b166f65454908be10b8781b1fb2ac61d3457aae0` |
| `artifacts/research/vla_fresh_holdout_five_seed.json` | `7a4468e79ea95bf549c1041713585123802e907581b4b70b6414ac0329e6cdb3` |
| `artifacts/research/recovery_comparison_100.json` | `0e66ff688f8c448e05e7c2b0c160b70584382a6f11411fb470d186e3e6137630` |
| `artifacts/research/recovery_candidate_ablation_100.json` | `40c3dffcaa857b3997aa24761f69fd5a8aa4c1c53eac5cdca71c224d74085b8a` |
| `artifacts/research/vla_closed_loop_50.json` | `6e6da4f9708bff7a1ad52e16d0c7c44fcc5b0e413cd28fe675a792e50a74a24e` |
| `artifacts/research/vla_closed_loop_contrast.json` | `9240a7f029523c0cd5132fad6afd5bc44e186eb46b9517cfb9f8bdfc51e0a1d0` |

The original six unrelated untracked files were not used to repair provenance and remain outside this audit's write scope.
