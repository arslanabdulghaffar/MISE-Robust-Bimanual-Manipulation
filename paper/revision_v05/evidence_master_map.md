# Master evidence map — manuscript v0.5

Evidence cutoff: `16166b661d4d593e43d005cb24e2e7f35fc6487f`, verified before drafting. This is a read-only reconstruction and publication map, not a new analysis. Historical files retain their original wording and bytes. Later archival, reviewer A3 uncertainty, Experiment A, and recovered-final Experiment B supersede the *status* of older matrix entries without changing the historical studies. In particular, recovery numerical records are now committed; the original Phase-5 contrast study remains one checkpoint, while Experiment B adds a separate complete five-checkpoint gated population.

The claim identifiers E01–E28 are editorial provenance anchors, not publications or new experiments. Source paths below are repository-relative. Full checkpoint identities and source hashes are preserved in the cited manifests/protocols and the v0.5 supplement. “No statistical method” means an implementation fact or architectural deduction, not an unreported significance test. Numerical values are copied from saved analyses; no statistical estimator, simulator, or model is rerun here. Main-paper section numbering follows the approved v0.5 structure. Supplement mappings name content rather than claiming that historical studies share a common protocol.

## Scope and terminology contract

Use **task-specific vision–language progress/skill gate**, **validated task DAG**, **constrained authorization**, **deterministic camera-guided motor execution**, **online verification**, **bounded deterministic recovery**, and **independent physical scoring**. The historical acronym VLA does not denote an action-generating foundation model here. “Completed” in an operational registry means a valid recorded episode, not a successful task. “Latest completed phase” denotes controller bookkeeping, not independent physical certification. “Oracle” in the clean study means the structural expected-phase control, not a physical-state oracle. Failure-state validity, supervised controller-phase labels, authorized continuation, and eventual task completion have separate definitions.

<a id="e01"></a>
## E01 — Hybrid architecture and control authority

- **Claim / experiment ID:** implemented separation of progress inference, permission, execution, verification, correction, and scoring; METHOD-AUTHORITY.
- **Evidence source:** `src/mise/full_task.py` (`advance`, `_prepare_step`, `_verify_step`, `FullTaskEvaluator`); `src/mise/planner.py`; `src/mise/learning/vla_runtime.py`; `docs/research/reproducibility-gap-audit.md`, REP17–32. Replaces v0.4 provenance M1–M5 without changing implementation.
- **Seed population / N / checkpoints:** implementation, no statistical population; five frozen gates only where a study uses them.
- **Metric / statistical method / exact result:** source-defined authority; no test. The model emits one class, not a motor command or new graph. A veto ends authorization. The rule accepts the already scheduled successor or stops; it does not select arbitrary actions. Confidence is logged but does not control permission.
- **Allowed wording:** “MISE separates these authorities in a bounded hybrid implementation.” Conditional deduction: with an unchanged deterministic execution/timing prefix, a veto-only gate cannot create an additional completed nominal trajectory.
- **Forbidden stronger wording:** novel general planner, learned low-level controller, learned recovery, beneficial abstention already established, safe stopping guarantee, globally preregistered architecture.
- **Placement / mapping:** main §§1, 3, 6; Figures 1 and 3; Table 1; supplement authority/source specification.

<a id="e02"></a>
## E02 — Graph and registered execution schedule

- **Claim / experiment ID:** seven symbolic nodes, six preparation/gate boundaries; METHOD-GRAPH.
- **Evidence source:** `src/mise/planner.py` goal construction; `src/mise/full_task.py` `_SIGNATURES`, `validate_full_plan`, schedule; `docs/research/vla-label-and-boundary-semantics.md`.
- **Seed population / N / checkpoints:** implementation; no sampled denominator.
- **Metric / method / exact result:** goal edges `1→3`, `3→4`, `4→5`, `1→6`; registered schedule `(1 ∥ 7), 2, 3, 4, 5, 6`; completed list `[1,7,2,3,4,5,6]`. Drawer node 1 and mug node 7 share the first execution phase; handoff reserves both arms. Up to six calls, fewer if stopped early. Node 7 has no separate learned decision.
- **Allowed wording:** “The specialized validator checks a supported DAG and schedule.” Numerical maximum of completed IDs 1–6 is valid for this monotonically ordered schedule.
- **Forbidden stronger wording:** arbitrary-DAG progress, seven learned calls, schedule-order edges presented as prerequisite edges, general collision-free parallel planning.
- **Placement / mapping:** main §3; Figure 2; Table 2.

<a id="e03"></a>
## E03 — Supervision, boundary timing, canonical text, and WAIT

- **Claim / experiment ID:** progress labels and next eligible phase are distinct; METHOD-SEMANTICS.
- **Evidence source:** `docs/research/vla-label-and-boundary-semantics.md`; `scripts/collect_full_task_data.py`; `scripts/build_vla_planner_dataset.py`; `scripts/run_vla_closed_loop_50.py`; `artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json`; committed fresh-holdout records; `paper/figures/v05/figs03_labeled_transitions.provenance.json` and archived `paper/revision_v05/frame_sources/fresh_seed8001_episode_metadata.json`.
- **Seed population / N / checkpoints:** label construction across original/fresh records; six illustrated calls from seed 9001/model 2026; clean log audit covers 250 learned episodes / 1,500 calls on 50 environments, not 1,500 independent tasks.
- **Metric / method / exact result:** collector order `advance → observe + active_step.id → env.step`. Full-task and matching-skill records receive active ID 1–6; sampled incompatible-skill record receives 0. Every frozen clean call uses `Set the table.`. Predictions `(1,1,2,3,5,5)` at eligible `(1,2,3,4,5,6)` yield two eligible-route and four completed-progress-route accepts; 100/200 such calls per checkpoint. Class 0 is command mismatch in training and rejection at runtime, not physical failure supervision or a wait-and-observe loop. Gate accepts `z_t ∈ {e_t} ∪ {c_t if defined}`.
- **Allowed wording:** “A pre-existing two-route rule was frozen before matched evaluation.” Rule existed at `d4a6ee2`, before corrected research training and later study freezes; earliest within-development ordering is unresolved. Boundary images are not automatically labeled training examples.
- **Labeled-image illustration:** Supplement Figure S3 displays ten unchanged JPEGs from source 8001, the first registered fresh-holdout seed: last/first retained observations around all five sampled phase changes. Targets and full-task catalog commands are copied exactly from the saved records, not replaced by canonical runtime text. These held-out observations illustrate target construction but are neither newly used training examples nor runtime boundary predictions. Original archived metadata members supply elapsed simulation times, action indices, active IDs and motion phases; their byte lengths and CRC32 match the frozen source inventory. Per-image completed-ID lists and independent physical predicates remain unavailable and null.
- **Forbidden stronger wording:** six correct next-action choices, phase-specific scheduler text supplied to model, WAIT trained on physical failures, rule selected before all exploratory inference.
- **Placement / mapping:** main §3 and §5.8; Figure 3; Table 2; supplement labeled transition plate / exact six-call table.

<a id="e04"></a>
## E04 — Dataset, model architecture, and corrected training

- **Claim / experiment ID:** auditable small task-specific classifier; VLA-SPLIT / VLA-TRAIN.
- **Evidence source:** `artifacts/research/vla_split_audit.json`; `eval/research/vla_reproducibility_five_seed_protocol.yaml`; `src/mise/learning/vla_planner.py`; `scripts/train_vla_planner.py`; per-seed `training_provenance.json`; `docs/research/reproducibility-gap-audit.md`, REP33–47.
- **Seed population / N / checkpoints:** training seeds 42, 123, 2026, 3407, 7777; original 20/5/4 represented train/validation/test source trajectories; failed planned test 62001 absent. Records 8,382/2,121/1,665; images 2,794/707/555; total 12,168 records / 4,056 images.
- **Metric / method / exact result:** seven classes; ResNet-18 ImageNet initialization, all parameters fine-tuned; learned token embeddings, masked mean, projection/fusion MLP; 11,415,623 parameters. Input 128×128 bilinear RGB, ImageNet normalization, no random augmentation. Fixed vocabulary/PAD/UNK, 24-token limit; no positional encoding. AdamW, learning rate 0.0002, weight decay 0.0001, batch 128, 12 epochs, cosine schedule. Reciprocal train-only counts `[2794,880,760,1120,600,1068,1160]` normalized by their weight mean. Maximum validation macro recall, earliest strict improvement; selected epochs 2/3/2/2/2. No inferential test.
- **Allowed wording:** “The historical all-split class-weight contamination was corrected before five-fit training.” Exact identity overlap is zero; retained-token-multiset permutations have the same mean-pooled text representation.
- **Forbidden stronger wording:** no leakage ever, pristine original test, broad relational language competence, model given graph/eligible phase, transformer language model, physical-failure-supervised WAIT.
- **Placement / mapping:** main §3, §§5.5–5.6; Figure 3; Table 5; supplement full vocabulary/settings/hashes.

<a id="e05"></a>
## E05 — Deterministic physical execution and online verification

- **Claim / experiment ID:** successful full-task motor control is engineered and camera-guided; METHOD-CONTROL.
- **Evidence source:** `src/mise/full_task.py`, `src/mise/full_vision.py`, `src/mise/sim.py`; scene builders; `docs/research/reproducibility-gap-audit.md`, REP01–19, REP29. Source hash for production controller `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7`.
- **Seed population / N / checkpoints:** controller specification; historical run-version qualifications in E28.
- **Metric / method / exact result:** two SO-101 arms, twelve actuated robot joints, 30 Hz control / 0.002 s physics timestep; fixed top camera; color-fiducial segmentation and calibrated projection supply XY/heading to deterministic IK/motion segments. Runtime placement checks: plate/mug ≤0.02 m, utensils ≤0.025 m and ≤20°, drawer travel ≥0.144 m. Spoon retrieval and handoff completion records acknowledge commanded transitions, not independent contact certification.
- **Allowed wording:** “No direct object teleportation/attachment is used by the registered execution mechanism.” The retained direct-write audit checks specified object-qpos blocks around controller advancement only. Scene colors/markers are visible in network inputs and deliberately aid deterministic localization; cue dependence is untested.
- **Forbidden stronger wording:** every online transition physically verified, learned motors, general object perception, comprehensive write isolation, marker invariance, actual hardware calibration.
- **Placement / mapping:** main §3 and §4; Figures 1, 9–12 where actual frames support them; Table 1; supplement contact/calibration/source limits.

<a id="e06"></a>
## E06 — Independent physical scoring

- **Claim / experiment ID:** controller completion and task completion are separate; METHOD-EVALUATION.
- **Evidence source:** `configs/full_evaluator.yaml`; `src/mise/evaluation.py`; `FullTaskEvaluator`; reproducibility audit REP20–28; clean and Experiment-A raw evaluator outputs.
- **Seed population / N / checkpoints:** implementation; demonstrated separation in E17 and E21.
- **Metric / method / exact result:** goal radius 0.02 m at configured XYZ bands; released objects with table support, speed ≤0.02 m/s, angular speed ≤0.10 rad/s for 1 s; mug tilt ≤15°, utensil alignment ≤20°. Contact normal force >0.001; both jaw bodies required for held labels. Drawer ≥0.8 normalized opening for 0.5 s plus A-contact history. Unsupported A-only→both→B-only transfer and 1 s retention required. Certificate is latched, not proof of current possession after later loss. Loss below 0.50 m, source-defined forbidden contacts, violations, or elapsed 180 s prevent full success. Separate runner cap 7,500 controls.
- **Allowed wording:** “Privileged simulator predicates score physical completion separately from the gate/controller.” These are evaluation-only signals, not gate inputs.
- **Forbidden stronger wording:** security sandbox, external physical sensor ground truth, formal safety certificate, stationary final image proves contact history, symbolic completion proves success.
- **Placement / mapping:** main §3, §4, §§5.3/5.8/5.9; Figure 1; Table 1; supplement exact predicates.

<a id="e07"></a>
## E07 — Recovery registry, selection, and bounds

- **Claim / experiment ID:** bounded deterministic correction, not learned ranking; METHOD-RECOVERY.
- **Evidence source:** `src/mise/supervisor.py`; `src/mise/full_task.py`; reproducibility audit REP48–59; `docs/research/paper-recovery-evidence-audit.md`.
- **Seed population / N / checkpoints:** implemented registry; no model.
- **Metric / method / exact result:** direct B regrasp, cautious B regrasp, oriented A fork regrasp. Filters use declared feasibility/preservation, arm, prior success ≥0.6, evidence count >0 and remaining time. Rank by `(duration_s + extra_cost)/success_rate`, then success and name. Direct/cautious scores 14/0.95 and 17/0.90; fixed ordering conditional on eligibility. At most two per-step attempts and 180 s absolute-simulator budget; fork has one applicable candidate. Default success priors 0.95/0.90/1.0 with evidence count 1 have no bound empirical calibration denominator; cautious cost 0.5 is seconds-equivalent engineering metadata. Primary gate studies disable persistent recovery memory.
- **Allowed wording:** “Fixed-score, feasibility-filtered selection among predefined corrective motions.” Camera-derived targets and changing available candidates are distinct from learned ranking.
- **Forbidden stronger wording:** empirical 95% candidate reliability, learned/state-adaptive ranking benefit, memory-learning result, verified collision-free feasibility, Experiment C performed.
- **Placement / mapping:** main §3, §§5.1/6.6/7; Figures 1 and 4; Table 4; supplement registry/cost details.

<a id="e08"></a>
## E08 — Historical matched recovery benefit

- **Claim / experiment ID:** bounded recovery improved this saved matched block; REC-100.
- **Evidence source:** `artifacts/research/recovery_comparison_100.json`; `artifacts/research/baseline_100.json`; `artifacts/research/reviewer_a3_uncertainty.json`; `docs/research/paper-evidence-archive.md`.
- **Seed population / N / checkpoints:** 2001–2100; 100 matched environments per condition; no learned gate. Baseline reused, not an additional independent 100.
- **Metric / method / exact result:** independent task success none 15/100, blind 15/100, default 96/100. Default-minus-each-control +81 pp; paired `(both,reference-only,candidate-only,neither)=(15,0,81,4)`; exact two-sided McNemar p `8.271806125530277e-25`; saved nominal 95% Tango score interval [72.2212,87.4852] pp. Marginal Wilson intervals saved separately. Recovery attempts 0/84/94 respectively.
- **Allowed wording:** “Large observed deterministic-recovery improvement in a historical matched single-task simulation study.” Numerical sources now committed retrospectively; not prospective confirmation.
- **Forbidden stronger wording:** learned-gate gain, learned recovery, population/general reliability, pre-outcome preregistration established by later archive.
- **Placement / mapping:** abstract, main §5.1, §6.6; Figure 4A; Table 4; supplement paired records.

<a id="e09"></a>
## E09 — Recovery registry restriction, not ranking isolation

- **Claim / experiment ID:** restricted registries alter outcomes; REGISTRY-100.
- **Evidence source:** `artifacts/research/recovery_candidate_ablation_100.json`; `artifacts/research/reviewer_a3_uncertainty.json`; archive and recovery audit; ablation source.
- **Seed population / N / checkpoints:** same 2001–2100 block / 100 matched environments; no learned model.
- **Metric / method / exact result:** direct-only 86, cautious-only 93, default 96 successes. Default-direct +10 pp, 10 gains/0 losses, exact p .001953125, Tango [5.5229,17.4366] pp. Default-cautious +3 pp, 3/0, p .25, Tango [−0.8103,8.4519] pp. Direct/cautious replace the entire registry, also removing fork correction. Exploratory, no prospectively frozen multiplicity family.
- **Allowed wording:** “Candidate-availability restrictions, not an isolated ranking comparison.” Experiment C is neither run nor necessary for the restricted manuscript claim.
- **Forbidden stronger wording:** default superior to cautious, ranking causally isolated, adaptive ranking optimal, equivalence.
- **Placement / mapping:** main §§5.1/6.6/7; Table 4; supplement registry comparison; reviewer W7 partial.

<a id="e10"></a>
## E10 — Combined physical envelope and visibility diagnostic

- **Claim / experiment ID:** severity jointly changes position/mass/friction; ROB-100 / VISIBILITY-100.
- **Evidence source:** `artifacts/research/robustness_severity_100.json`; `artifacts/research/perception_visibility_ceiling_100.json`; `eval/research/robustness_100.yaml`; severity/fallback scripts; recovery audit.
- **Seed population / N / checkpoints:** 3001–3100; 100 matched seeds at each 1×/2×/3×/4×; no learned gate. Different population from REC-100.
- **Metric / method / exact result:** success 91/62/31/12 per 100; saved marginal Wilson95% [83.774,95.193], [52.210,70.902], [22.780,40.626], [6.999,19.812]%. Nominal XY plate/mug ±0.006 m, spoon/fork ±0.003 m; shared scene mass/inertia multiplier [0.97,1.03], friction [0.95,1.05]; deviations scale jointly. Fallback leaves every per-seed binary outcome unchanged; affected episodes 0/4/26/41; calls 0/4/37/60. Descriptive, not factor-specific inference.
- **Allowed wording:** “A combined operating-envelope boundary; this particular visibility fallback alone did not rescue task completion.”
- **Forbidden stronger wording:** isolated causal mass/position/friction effect, perception unimportant, 400 independent environments, 91/100 contradicts 96/100.
- **Placement / mapping:** main §5.2; Figure 4B; Table 4; supplement exact ranges/fallback.

<a id="e11"></a>
## E11 — Selected handoff and fork failure diagnoses

- **Claim / experiment ID:** selected traces characterize failure patterns; HANDOFF-TRACE / FORK-TRACE.
- **Evidence source:** `artifacts/research/handoff_trace.json`; `artifacts/research/fork_recovery_trace.json`; `artifacts/research/fork_recovery_dev_10.json`; recovery audit and master experiment index.
- **Seed population / N / checkpoints:** selected severity×seed failures from robustness studies; handoff 50 cases / 28 unique seeds, fork 36 cases / 28 unique seeds, not random population samples; no learned gate.
- **Metric / method / exact result:** handoff 39 receiver never retained after donor release, 8 retention observed but uncertified, 3 dual grasp never established. Fork 72 handler calls =36 scheduling+36 already-attempted stops. Four fork development variants retain identical outcomes 3/10 at 3× and 1/10 at 4×. Descriptive taxonomy; no population CI or causal estimate.
- **Allowed wording:** “Receiver retention was the most frequent pattern in these selected cases.” Selected traces cannot establish later clean failures' dynamics.
- **Forbidden stronger wording:** 78% of all handoffs fail this way, universal root cause, orientation/budget modification solves fork failures.
- **Placement / mapping:** main §5.3, §6.7; existing-frame Figures 10/12 only within recorded scope; supplement trace taxonomy.

<a id="e12"></a>
## E12 — Readiness diagnostic confirmation

- **Claim / experiment ID:** conditional diagnostic performance, not efficacy; READY-DEV / READY-CONF.
- **Evidence source:** `artifacts/research/handoff_proprioception_dev_2x.json`; `artifacts/research/handoff_readiness_confirm_100.json`; `artifacts/research/handoff_readiness_confirm_summary.json`; threshold config; `docs/research/readiness-dwell-provenance-reconciliation.md`.
- **Seed population / N / checkpoints:** development 3001–3100, 94 reached; confirmation 5001–5100, 93 reached /100 assigned; no learned VLA.
- **Metric / method / exact result:** standard deviation of ten actual receiver-gripper samples, ddof0, about0.300 s span, threshold ≤0.003489705660270892 rad. Confirmation TP56/FP0/TN27/FN10, eventual certified positives66, predicted insecure37. Sensitivity56/66=84.8485% (Wilson [74.307,91.556]); specificity27/27=100% ([87.544,100]). Point-estimate criteria pass; no AUC supplied.
- **Allowed wording:** “Frozen proprioceptive signal predicts eventual certification among reached episodes.” Raw `development_only:true` inconsistency remains disclosed; 37 is not the dwell hold count.
- **Forbidden stronger wording:** guaranteed secure grasp, independent ten samples, real-time contact certificate, supported development AUC.
- **Placement / mapping:** main §5.4; Table 4 or supplement readiness table; diagnostic figure separately labeled from dwell.

<a id="e13"></a>
## E13 — Dwell efficacy failed confirmation

- **Claim / experiment ID:** positive point estimate did not meet primary efficacy criterion; DWELL-DEV / DWELL-CONF.
- **Evidence source:** `artifacts/research/handoff_stability_dwell_dev_20_analysis.json`; `artifacts/research/handoff_dwell_confirm_100.json`; `artifacts/research/handoff_dwell_confirm_100_analysis.json`; `artifacts/research/reviewer_a3_uncertainty.json`; reconciliation report.
- **Seed population / N / checkpoints:** development 6001–6020, 20; confirmation 7001–7100, 100 all-task / same93 reached in all three arms; distinct from READY-CONF. No learned gate/checkpoint. Older different study reused some numeric seeds.
- **Metric / method / exact result:** development14/20 baseline vs17/20 always/gated, p .25. Confirmed certified handoff baseline68/93, always72/93, gated73/93; primary7 gains/2 losses, +5.376344 pp, exact McNemar .1796875, nominal Tango [−1.1519,12.9671] pp. Task63/100,70/100,68/100; gated-baseline +5 pp, p .125, Tango [−0.2472,11.6487]. Inserted1s holds0/93/33. Baseline readiness not logged; both intervention arms recorded33 insecure.
- **Allowed wording:** “The primary efficacy confirmation failed; this does not establish no effect.” Maintain reached versus all-assigned endpoints and independent populations.
- **Forbidden stronger wording:** dwell proven effective, equivalence, 64.5% faster task execution, 66-vs68 discrepancy corrected by changing data.
- **Placement / mapping:** main §5.4, §6.7, §7; Table 4; supplement full arm/comparison details.

<a id="e14"></a>
## E14 — Corrected five-fit fixed-test performance

- **Claim / experiment ID:** stable narrow-test measurement; VLA-5SEED.
- **Evidence source:** `artifacts/research/vla_five_seed_reproducibility.json`; `docs/research/vla-five-seed-reproducibility.md`; per-fit metrics/provenance.
- **Seed population / N / checkpoints:** five frozen seeds42/123/2026/3407/7777, same four represented original test trajectories62000/62002/62003/62004;1,665 records/555images.
- **Metric / method / exact result:** each accuracy/macro recall/macroF1=1.0; model mean1.0, sampleSD0. Dedicated different-phase swap original-label agreement0% on555records; matching/blocked/paired-language diagnostics100%. These are bounded metrics and model variation, not confidence intervals over new tasks.
- **Allowed wording:** “All five corrected fits obtained perfect performance on the same narrow, previously inspected test.” Swaps demonstrate input sensitivity, not replacement-phase correctness.
- **Forbidden stronger wording:** perfect physical success, general reasoning, diverse held-out benchmark, 5×4 independent trajectory sample.
- **Placement / mapping:** main §5.5; Table 5; supplement modality details.

<a id="e15"></a>
## E15 — Fresh holdout and trajectory-level uncertainty

- **Claim / experiment ID:** high but imperfect success-conditioned fresh performance; VLA-FRESH / A3-OFFLINE.
- **Evidence source:** `artifacts/research/vla_fresh_holdout_audit.json`; `artifacts/research/vla_fresh_holdout_five_seed.json`; `artifacts/research/reviewer_a3_uncertainty.json`; fresh/A3 reports; tracked JPEGs/records.
- **Seed population / N / checkpoints:** attempted 8001–8025; represented 24 excluding 8024; 3,360 images / 10,080 records; five fixed corrected checkpoints.
- **Metric / method / exact result:** record-weighted equal-model-mean accuracy 97.3333%; model SD 0.0129349 pp; retrospective whole-trajectory bootstrap 95% [97.2209,97.4450]%; 10,000 shared draws, PCG64(271828), no model/frame resampling. Trajectory-mean median 97.3430%, Q1–Q3 97.1014–97.5845%, range 96.8599–97.7489%; each model 0/24 all-record-perfect trajectories. Fresh macro recall 96.333%, macro F1 96.926%; handoff-class recall 87.5% from original saved report.
- **Allowed wording:** “Conditional on 24 successfully verified source trajectories within the same task.” A3 intervals are nominal approximate percentile intervals; they do not repair selection/narrowness.
- **Forbidden stronger wording:** 25 represented trajectories, 97.3333% physical success, model SD as CI, 120 independent trajectories, broad generalization.
- **Placement / mapping:** abstract, main §5.6; Table 5; supplement trajectory details/A3.

<a id="e16"></a>
## E16 — Offline visual and language robustness

- **Claim / experiment ID:** condition-specific offline accuracy can degrade and does not substitute for boundary testing; VLA-OOD / A3-OOD.
- **Evidence source:** `artifacts/research/vla_ood_five_seed.json`; all 24 condition files in `artifacts/research/vla_ood_per_condition/`; protocol/templates; `artifacts/research/reviewer_a3_uncertainty.json`; OOD/A3 reports.
- **Seed population / N / checkpoints:** same 24 fresh sources, 10,080 dependent records/checkpoint/condition, five frozen models; clean reused plus 24 new conditions, not 25 independent datasets.
- **Metric / method / exact result:** selected panel means and saved trajectory-bootstrap 95%: strong brightness factor .45 = 85.6111 [84.9008,86.1619]%; strong contrast factor .25 = 60.3056 [59.8313,60.7609]%; strong blur 3 px = 80.0675 [79.6146,80.4768]%; strong combined brightness .45 + language 2 = 78.9921 [78.4848,79.4115]%; language 3 = 87.8552 [87.6803,88.0357]%. Strong-contrast model accuracies 52.777778/63.690476/80.376984/48.640873/56.041667% in seed order. All conditions/per-model metrics remain in supplement; no image transform/inference is rerun.
- **Allowed wording:** “Aggregate offline accuracy did not guarantee correct authorization in later matched boundary evaluation.” Different populations, same checkpoint identities.
- **Forbidden stronger wording:** offline–online correlation, model-population inference, all corruptions quantified by the six A3 intervals, language as ordinal severity, controller-perception OOD.
- **Placement / mapping:** main §5.7; Figure 5A; Table 5; supplement all-conditions table. Table S10 (`paper/tables/v05/tabs10_class_recall_deltas.{md,csv,json}`) preserves all 25×7 archived class-recall differences and per-model support counts; only stored mean × 100 and display rounding are applied.

<a id="e17"></a>
## E17 — Clean matched closed-loop study

- **Claim / experiment ID:** no demonstrated clean gate benefit; VLA-CL50 / Phase 4.
- **Evidence source:** `artifacts/research/vla_closed_loop_50.json`; `artifacts/research/vla_closed_loop_50_analysis.json`; `artifacts/research/vla_closed_loop_final_audit.json`; `artifacts/research/reviewer_a3_uncertainty.json`; clean report.
- **Seed population / N / checkpoints:** 9001–9050; 50 matched environments × seven variants = 350 episodes; ungated, structural control, five corrected gates.
- **Metric / method / exact result:** every variant 47/50, shared physical failures 9004/9007/9043, zero learned rejects; 300 calls/checkpoint. Ten separate gate-control comparisons all (47,0,0,3), effect 0, exact p 1, Holm p 1; A3 nominal Tango [−7.1348,7.1348] pp. Marginal Wilson approximately 83.78–97.94%.
- **Allowed wording:** “Identical observed success vectors under the matched clean protocol; no demonstrated completion advantage.”
- **Forbidden stronger wording:** equivalence, noninferiority, 350 independent environments, gate physically repairs failures, learned control.
- **Placement / mapping:** abstract, main §5.8; Table 5 or study index; supplement paired outcomes and calls.

<a id="e18"></a>
## E18 — Historical one-checkpoint targeted contrast

- **Claim / experiment ID:** original targeted observation, not final panel result; VLA-CONTRAST / Phase 5.
- **Evidence source:** `artifacts/research/vla_closed_loop_contrast.json`; `artifacts/research/vla_closed_loop_contrast_analysis.json`; `artifacts/research/reviewer_a3_uncertainty.json`; `docs/research/vla-closed-loop-contrast.md`.
- **Seed population / N / checkpoints:** 9101–9130, 30 matched environments, four variants; checkpoint 2026 only.
- **Metric / method / exact result:** ungated/clean/moderate 29/30; strong 0/30; 30 gate stops but 29 additional failures, seed 9111 already physical failure. Strong-clean −96.6667 pp; exact p 3.725290298461914e-9; historical Holm-two 7.450580596923828e-9; A3 Tango [−99.4091,−74.3424] pp. Strong prediction 2 at boundary 4, legal {3,4}.
- **Allowed wording:** “The earlier one-checkpoint study motivated replication; its 29 additional failures remain unchanged.”
- **Forbidden stronger wording:** replace old 29 with 30, original five-checkpoint study, unexecuted suffix physical outcomes observed, 1,1,2,2 temporally regresses.
- **Placement / mapping:** brief main §5.10 context; supplement historical comparison; do not displace Experiment B.

<a id="e19"></a>
## E19 — Experiment A population, sealing, and missingness

- **Claim / experiment ID:** actual physical-invalidity boundary study completed with inferential missingness gate; EXP-A.
- **Evidence source:** `artifacts/research/useful_veto_study.json`; `artifacts/research/useful_veto_analysis.json`; `artifacts/research/useful_veto_uncertainty.json`; `artifacts/research/reviewer_useful_veto_recovery_v1/publication_data.json`; final verification; `docs/research/useful-veto-study.md`.
- **Seed population / N / checkpoints:** source 11001–11050; 50 assigned source IDs × two boundaries × two assignments = 200 slots; 197 observed, 3 technical missing; five VLA and five image-only fits plus constant/schedule/applicable deterministic control.
- **Metric / method / exact result:** missing 11024/B3 disturbance and 11024/B5 both assignments. 99 B3 states, 98 B5 states; 95 valid / 102 invalid; boundary-unreached / physical-indeterminate / generation-failed / integrity-failure counts 0. Physical truth and blinded AI-assisted observability sealed before learned inference; 1,970 learned predictions. Primary/macro contrasts null; uncertainty status `blocked_missing_state_records`; bootstrap not executed. No imputation/replacement.
- **Allowed wording:** “Observed boundary diagnostics under the frozen 200-slot assignment; registered inference withheld.” AI-assisted ratings are not independent human annotations.
- **Forbidden stronger wording:** 197 complete assigned experiment, missing states invalid, statistically significant monitor difference, bootstrap CI, available-case primary substitute.
- **Placement / mapping:** main §4, §5.9, §7; Figure 6; Table 6; supplement full counts/missingness/seals.

<a id="e20"></a>
## E20 — Experiment A visible B3 prerequisite

- **Claim / experiment ID:** no useful learned invalid-state rejection; EXP-A-B3.
- **Evidence source:** E19 sources, normalized observed decisions and publication confusions.
- **Seed population / N / checkpoints:** 50 valid states / 50 sources; 49 invalid states / 49 sources; five fixed VLA + five image-only checkpoints.
- **Metric / method / exact result:** each learned fit 50/50 valid accepts, 0/50 false veto, 0/49 invalid rejects, 49/49 inappropriate continues. All predict phase 2, legal {2,3}. Always-continue matches. Non-fitted canonical-text constant class 6 rejects everything: 0/50 valid accept, 49/49 invalid reject, 100% false veto. Deterministic camera-drawer monitor 50/50 valid accept + 49/49 invalid reject. Descriptive only, no CI/primary contrast.
- **Allowed wording:** “All five learned gates failed to discriminate the observed visible B3 prerequisite losses, while the applicable deterministic monitor separated them.”
- **Forbidden stronger wording:** useful learned safety monitor, positive beneficial veto, trained text-only model, deterministic rule generalizes across all boundaries.
- **Placement / mapping:** abstract, main §5.9, §5.11, §6.2; Figures 6 and 8; Table 6.

<a id="e21"></a>
## E21 — Experiment A B5, visibility, and subsequent continuation

- **Claim / experiment ID:** negative learned discrimination with explicit partial-observability limit; EXP-A-B5.
- **Evidence source:** E19 sources; native blinded annotations; physical truth and continuation records.
- **Seed population / N / checkpoints:** 45 valid states / 45 source clusters; 53 invalid states / 49 source clusters; 98 B5 states; all ten learned checkpoints. B3/B5 and sham/disturbance are dependent within source.
- **Metric / method / exact result:** each learned fit 45/45 valid accept and 0/53 invalid reject, only legal 4/5 predictions. B5 invalid 47 target loss + 4 pre-existing + 1 mixed + 1 history-only. All 98 images partially visible/occluded; camera-drawer control N/A. B3 invalid 49 clear-cue; B3 valid 34 partial + 16 history-dependent. Schedule-only continuations: B3 sham 48/50 success, disturbance 0/49; B5 sham 46/49, disturbance 46/49. B5 target-loss 47/47 eventual success with recovery activation does not change pre-continuation invalidity. Six controller-done non-successes lack handoff certification.
- **Allowed wording:** “The gate did not reject these states; B5 does not establish inferability of hidden retention history from one image.” Continuations are not executed learned-veto branches.
- **Forbidden stronger wording:** all invalidity irreversible task failure, physical truth inferred from assignment, causal recovery effect from uncontrolled continuations, B5 deterministic control failed, hidden post-veto suffix imputed.
- **Placement / mapping:** main §5.9, §6.2/6.5, §7; Figures 6/8/12 where archived frames permit; Table 6; supplement strata/continuations.

<a id="e22"></a>
## E22 — Experiment B admission, populations, and amendment

- **Claim / experiment ID:** registered gated primary family complete; EXP-B-RECOVERED.
- **Evidence source:** `artifacts/research/vla_five_checkpoint_contrast_recovered_final_{study,analysis,publication_data,secondary,provenance,independent_audit}.json`; recovered-final report/interpretation; execution authority sidecar.
- **Seed population / N / checkpoints:** 12001–12030; 30 matched environment blocks, five frozen checkpoints × three conditions = 450 gated; 30 ungated assigned; 480 total.
- **Metric / method / exact result:** 479 completed records, 450/450 gated, 29/30 ungated; permanent `seed_12014_ungated` CLAIMED_INCOMPLETE, cause UNKNOWN. V4/V5 estimand-specific completeness amendment after 208 completions before 271 remaining executions; not original preregistration. All ten primary pairs retain 12014; unavailable control-dependent checks `passed:null`, never true. New segment 271 once-only clean exits, 0 native terminations, no STOP. Independent artifact audit PASS; no inferential ungated summary.
- **Allowed wording:** “Complete registered gated comparisons under an explicitly post-interruption completeness amendment; secondary shared control incomplete.”
- **Forbidden stronger wording:** 480 complete, orphan physical failure, original preregistration of V4/V5, all control checks valid, rerun/imputation, 29-seed primary population.
- **Placement / mapping:** main §4, §5.10, §7; Figure 7 caption; Tables 3/7; supplement amendment chronology and proofs.

<a id="e23"></a>
## E23 — Experiment B all ten primary comparisons

- **Claim / experiment ID:** strong-contrast task-success collapse repeats across every fixed fit; EXP-B-PRIMARY.
- **Evidence source:** recovered-final analysis `primary_comparisons`, `variants`, `finite_panel_descriptive`; unchanged publication data.
- **Seed population / N / checkpoints:** 12001–12030, n=30 each comparison; checkpoints 42/123/2026/3407/7777; ten comparisons, two for each fit.
- **Metric / method / exact result:** each fit clean 30/30, moderate factor 0.5 = 30/30, strong factor 0.25 = 0/30. Each moderate-clean 0 pp, Tango 95% [−11.351339317396873,+11.351339317396873] pp, raw p 1, Holm p 1, tuple (30,0,0,0). Each strong-clean −100 pp, Tango [−100,−77.29732136520795] pp, raw exact McNemar `1.862645149230957e-9`, Holm full-ten `1.862645149230957e-8`, tuple (0,30,0,0). Nominal paired-score intervals are not exact or familywise adjusted. Fixed-panel mean effects 0/−100 pp, SD 0 both, no model resampling.
- **Allowed wording:** “Strong-contrast authorization failure replicated across all five frozen checkpoints.” Moderate observations show no discordance, not equivalence.
- **Forbidden stronger wording:** 150 independent environments, model-population inference, arbitrary OOD robustness, multiplicity-adjusted Tango CI, one-checkpoint final conclusion.
- **Placement / mapping:** abstract, main §5.10; Figures 5B and 7; Table 7 contains all ten rows; supplement full transition seeds.

<a id="e24"></a>
## E24 — Experiment B mechanisms and descriptive offline join

- **Claim / experiment ID:** common endpoint, heterogeneous authorization errors; EXP-B-SECONDARY.
- **Evidence source:** recovered-final secondary `gated_episode_matrix`, `variant_descriptive_summaries`, `offline_strong_to_closed_loop_join`; final interpretation.
- **Seed population / N / checkpoints:** same 30 environment blocks / five fits; offline join uses separate 24 fresh sources / 10,080 records per fit with identical hashes.
- **Metric / method / exact result:** checkpoint 42 rejects B1 in 26 and B3 in 4, predicts 6 (legal {1}/{2,3}); 123 B4 all 30, predicts 6; 2026/3407 B4 all 30, predicts 2; 7777 B4 all 30, predicts 2 in 29 and 1 at 12028 (legal {3,4}). Each strong variant 30/30 episode rejects; clean/moderate 0. 2026/3407 sequence 1,1,2,2 is lag/stall, not temporal decrease. Checkpoint 42 B3 conditional rejection 4/4, not 4/30; later decisions UNOBSERVED. Each clean/moderate variant 35 recovery attempts across 30 episodes; strong 0 due to early stopping. Offline accuracies as E16; no correlation/heterogeneity test.
- **Allowed wording:** “Endpoint collapse was consistent; first rejection boundary and illegal class differed.” Offline accuracy does not guarantee boundary authorization in this bounded comparison.
- **Forbidden stronger wording:** same universal stale-phase mechanism, reduced recovery proves performance/efficiency/safety, controller camera corrupted, physical rollback, unobserved handoff outcomes.
- **Placement / mapping:** main §5.10, §6.3; Figures 5C and 7C; Table 7 + supplement mechanism tables.

<a id="e25"></a>
## E25 — ACT development, not a competitive baseline

- **Claim / experiment ID:** failed full-table development comparators; ACT-FULLDEV, separate ACT-MUG.
- **Evidence source:** `artifacts/eval/full_task_smoke_63000.json`; `artifacts/eval/full_task_v2_smoke_63000.json`; archived training logs/manifests; `docs/research/paper-evidence-archive.md`; mug summary.
- **Seed population / N / checkpoints:** two development candidates, each on the same one smoke environment 63000; evaluated weight binding absent. Separate mug-context study 50000–50009 plus one smoke 50010.
- **Metric / method / exact result:** full table each 0/1 despite controller done, 4,131 actions / ~139.3 s; minimum validation action MAE 0.010068129997836954 rad at 8,000 and 0.009804490870970305 at 7,250; validation 7,050 correlated observations. Mug-context 10/10 is not full-table evidence. No test.
- **Allowed wording:** “Development history does not establish an adequately matched learned-policy benchmark.”
- **Forbidden stronger wording:** MISE outperforms ACT/state of the art, all learned motors fail, checkpoint bytes retrospectively bound by archive.
- **Placement / mapping:** brief main §5.12/§7; supplement ACT history only.

<a id="e26"></a>
## E26 — Secondary component timing and legacy Intel measurement

- **Claim / experiment ID:** implementation timings, not deployment validation; VLA-RUNTIME / INTEL-LEGACY.
- **Evidence source:** clean raw decision timings; `docs/evidence/intel/intel_vla_openvino_benchmark.json`; `artifacts/models/vla_planner_v1/openvino/model_manifest.json`; v0.4 Table S6; archive.
- **Seed population / N / checkpoints:** 300 synchronized clean prediction calls per corrected model on the 50 environments; legacy Intel one prototype model, one machine / three devices, 300 timed calls after 30 warmups with prepared sample, 50 record accuracy samples/device.
- **Metric / method / exact result:** corrected timing includes preprocessing / excludes rendering and model construction; mean across five model-level prediction means 5.734 ms, sample SD 0.584 ms, with the first VLA-42 call of 345.993 ms retained. Fixed execution order is not randomized. Legacy Core Ultra 7 155H CPU / Arc iGPU / AI Boost NPU timing uses a different historical classifier and prepared inputs: p50 7.354000 / 0.963650 / 2.078500 ms, p95 11.468480 / 1.314270 / 2.900525 ms. Legacy export 30/30 parity, max logit difference 2.86102294921875e-6. Timing table copies original means/percentiles without new benchmark. No independent task-throughput test.
- **Allowed wording:** “Historical secondary component measurements illustrate execution compatibility on tested compute devices.”
- **Forbidden stronger wording:** corrected frozen-model Intel benchmark, real-robot validation, end-to-end latency, safety/throughput guarantee, legacy accuracy as clean holdout.
- **Placement / mapping:** main §5.12 briefly; supplement hardware/timing table.

<a id="e27"></a>
## E27 — Combined A+B scientific interpretation

- **Claim / experiment ID:** task-progress recognition, prerequisite monitoring, and robust authorization are different properties in this system; SYNTHESIS-A-B.
- **Evidence source:** E14–E24; explicitly combined Experiments A and B, not pooled statistics.
- **Seed population / N / checkpoints:** retain A's 50 sources / 200 assigned slots and B's 30 environment blocks / 450 gated separately; five fixed checkpoint identities shared where bound; no summed N.
- **Metric / method / exact result:** A's learned gates accept all observed valid and invalid states; B's clean/moderate gates authorize and succeed 30/30 each, strong gate-only contrast rejects all same-fit 30 episodes. No joint estimator, test, correlation, theorem, or model-population inference.
- **Allowed wording:** “The bounded MISE evaluation exposes a mismatch: classification competence did not supply useful invalid-state discrimination, and an observation-only intervention could create catastrophic vetoes.” A+B address both parts of W9; W1 is reframed as negative systems analysis.
- **Forbidden stronger wording:** universal theorem about VLAs, proven safety, beneficial veto, progress gates always harmful, Experiment B alone answers the invalid-state question.
- **Placement / mapping:** abstract, main §§1/5.11/6/8; Figure 8; Figures 6–7 cross-reference.

<a id="e28"></a>
## E28 — Provenance, chronology, and remaining replication limits

- **Claim / experiment ID:** traceable result archive with visible historical gaps; PROVENANCE-AUDIT.
- **Evidence source:** `docs/research/master-experiment-index.md`; `artifacts/research/master_experiment_index.json`; `artifacts/research/paper_evidence_archive_manifest.json`; reproducibility/reconciliation reports; frozen protocols; recovered-final independent audit. New publication-only frame provenance: `paper/revision_v05/FRAME_INVENTORY_AND_GAPS.md`, `paper/revision_v05/frame_inventory_v05.json`, `frame_sources/seed1001_run119f0c7b9331/`, and `paper/figures/v05/fig09_nominal_sequence.provenance.json` through `paper/figures/v05/fig12_invalid_state.provenance.json`.
- **Seed population / N / checkpoints:** audit objects, not experimental samples; old index 31 studies / 110 bound records; retrospective archive 78 text files / 3,357,479 bytes; B final audit 5,082 unique inputs / 464,113,505 bytes verified at the export phase.
- **Metric / method / exact result:** read-only identity/source audit; unknown historical execution HEADs remain unknown. Source-blob identity, run HEAD, protocol freeze, result archive commit, and later push are different facts. Original recovery timestamps precede first journal-protocol commit. ACT evaluated-checkpoint binding missing; large NPZ/traces/some weights and A snapshots not all archived. Exact current/later run versions are not backfilled into historical records. Overall hypothesis is retrospective synthesis.
- **Archived-image identity and limits:** Figures 9–11 decode the existing 2 Hz, 256×256 overhead video for historical seed 1001, run `119f0c7b9331`, selected as the first successful, unassisted, nominal full-task recording in the frozen 1001–1010 order. Original manifest, run, summary, trace, and video are archived byte-for-byte with checked hashes. Controller SHA-256 `63a60dddd841fa3c0a4fc7534d630260b068e8bd36c85e6e5bf908787139259c` is historical, not the final A/B executor identity. The episode has one logged spoon-placement recovery: trigger 96.3 s, success 109.8 s, attempt 1 of maximum 2. Figure 9 has 16 panels; Figures 10 and 11 each have 12, with declared overview/micro-sequence reuse. They are not added experimental observations. Per-frame privileged contact state was not saved; phase captions describe commanded events and the terminal evaluator alone certifies final success. Figure 12 contains three actual boundary images from Experiment-A seed 11001/B3: common pre-state and two parallel branches, not a three-step intervention movie. Population conclusions still use E19–E21, not the selected illustration.
- **Allowed wording:** “Committed numerical provenance improves inspectability without repairing missing historical bindings.” User-approved publication phase performs only frozen-data arithmetic and formatting; no Experiment C.
- **Forbidden stronger wording:** complete globally preregistered study, fully self-contained replication from all Git data, unknown run versions invented, permanent orphan cause explained; historical frames as final learned-gate/A/B motion runs; nominal as recovery-free; invented missing contact frames or contact certification from appearance.
- **Placement / mapping:** main §4/§7/declarations; supplement full study index and chronology; author-review gaps.

## Statistical and literature boundaries

Methods use existing saved Wilson marginal intervals, exact two-sided McNemar tests, Tango paired-score effect intervals, the study-specific Holm families, and A3 trajectory-cluster percentile uncertainty only. Statistical references R25–R29 support method identity, not validation of this simulator population. No citation imports physical results or safety guarantees from another system. R01–R24 identity/claims remain governed by the v0.5 reference audit and focused closest-work comparison. No “first,” general-VLA, modern-policy superiority, or real-robot claim is supported.

## Publication mapping and gap handling

Main figure numbers 1–12 follow the author-approved plan; Figures 9–12 use only the archived images and carry per-panel provenance. A missing synchronized successful-versus-failed contact-aligned sequence remains an author-review gap, not synthetic replacement evidence. Table 1 = authority (E01/E05–E07), Table 2 = schedule (E02/E03), Table 3 = study index (E08–E26/E28), Table 4 = recovery/physical (E08–E13), Table 5 = classifier/clean (E14–E17), Table 6 = Experiment A (E19–E21), Table 7 = Experiment B (E22–E24). Extra detail belongs in supplement; different seed blocks must never be pooled to simplify a plot or table.
