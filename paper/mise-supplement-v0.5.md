# Supplement to MISE: A Simulation Study of Constrained Vision–Language Progress Gating for Bimanual Manipulation

Author-review supplement v0.5; frozen experimental HEAD `16166b661d4d593e43d005cb24e2e7f35fc6487f`. Companion: [main manuscript](mise-manuscript-v0.5.md). All tables and figures project saved results; no inference, simulator execution, bootstrap, or statistical test was rerun. Exact source selectors and hashes accompany the [publication data](tables/v05/publication_values_v05.json). The [evidence master map](revision_v05/evidence_master_map.md) controls claim scope.

## S1. Complete experimental index and chronology

The expanded index distinguishes the 31 historical study records from the subsequently completed A, B, and A3 packages. Repeated seed IDs across different protocols do not justify pooling studies. A retained matching source blob is not an executed repository-HEAD attestation; an archival commit is not a prospective protocol freeze. Full machine-readable recorded bindings are retained in the publication payload instead of implying a common revision for every result.

<!-- BEGIN TABLE: tables/v05/tabs01_complete_study_index.md -->

**Table S1. Complete study index (31 frozen historical records plus current A/B and A3).**
Each record preserves source-level provenance. No common execution revision is invented for historical studies. Full hashes and exact retained seed lists are copied without change into publication_values_v05.json (study_index); shortened hash prefixes below are display identifiers, not substituted identities.
### REC-100: Matched registered recovery comparison

- Scientific question: Does availability/use of registered camera-grounded correction rescue natural failures?
- Population / seeds / N: independent environment units: 100; condition episodes: 300; variants: none, blind_retry, adaptive; environment seed range inclusive: 2001, 2100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Saved source bindings; full values in machine index.
- Perturbation / task domain: Nominal table setting; recovery availability/mode varied.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical matched exploratory; freeze commit not established.
- Conclusion: None 15/100; blind retry 15/100; default adaptive 96/100. Paired no-recovery or blind→adaptive: 15 both, 0 losses, 81 rescues, 4 neither.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Creation times precede first retained journal-protocol/script commit c026d68; not retrospectively preregistered., baseline_100 duplicates the adaptive cohort, not 100 extra independent trials., VLA absent; ranking and registered-correction availability are not isolated.
- Evidence: `artifacts/research/recovery_comparison_100.json`; `artifacts/research/baseline_100.json`

### REG-100: Whole recovery registry restrictions

- Scientific question: How do direct-only and cautious-only registries compare with the default registry?
- Population / seeds / N: independent environment units: 100; condition episodes: 200; variants: direct_only, cautious_only; shared reference: REC-100 adaptive, not newly independent; environment seed range inclusive: 2001, 2100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: Nominal table setting; entire direct/cautious recovery registries substituted.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical matched exploratory; freeze commit not established.
- Conclusion: Direct-only 86/100; cautious-only 93/100; shared default reference 96/100.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Raw ablation lacks embedded source hashes., Restrictions replace whole registry, including removing default fork candidate: not a pure ranking ablation.
- Evidence: `artifacts/research/recovery_candidate_ablation_100.json`

### ROB-100: Joint physical severity study

- Scientific question: How does performance vary under jointly scaled XY, mass and friction perturbations?
- Population / seeds / N: independent environment units: 100; condition episodes: 400; severity multipliers: 1, 2, 3, 4; environment seed range inclusive: 3001, 3100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: Joint XY-position, mass and friction deviation scaled 1×–4×.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical matched exploratory; freeze commit not established.
- Conclusion: At 1×/2×/3×/4×: 91/62/31/12 full-task successes per 100 seeds.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Result creation predates initial journal-protocol commit; repeated conditions do not create 400 independent seeds., Different block from REC-100; 91/100 versus 96/100 is not a same-population inconsistency.
- Evidence: `artifacts/research/robustness_severity_100.json`

### VIS-100: Visibility-exception fallback diagnostic

- Scientific question: Does privileged localization at specific RGB-visibility exceptions rescue the saved severity failures?
- Population / seeds / N: independent environment units: 100; condition episodes: 400; matched reference: ROB-100 at each severity; environment seed range inclusive: 3001, 3100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: Same joint physical envelope; privileged localization only at visibility exceptions.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: privileged diagnostic exploratory; freeze commit not established.
- Conclusion: At 1×/2×/3×/4×: 91/62/31/12 successes; 0/4/26/41 fallback episodes and 0/4/37/60 calls. All success outcomes match ROB-100.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Not deployable perception or a general upper bound., No rescues does not imply vision is irrelevant or equivalence.
- Evidence: `artifacts/research/perception_visibility_ceiling_100.json`

### FORK-DIAG: Selected fork-recovery mechanism trace

- Scientific question: Why does fork recovery stop in selected visibility-fallback failures?
- Population / seeds / N: independent environment units: 28; selected severity seed cases: 36; handler events: 72; selection: VIS-100 exhausted-fork cases; 1 at 2×, 13 at 3×, 22 at 4×; exact recorded environment seed ids: 3007, 3011, 3012, 3013, 3020, 3027, 3035, 3039, 3044, 3045, 3046, 3050, 3054, 3063, 3071, 3073, 3076, 3080, 3084, 3086, 3087, 3089, 3094, 3095, 3096, 3098, 3099, 3100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: Selected exhausted-correction cases from the physical severity study.
- Primary endpoint: Recorded supervisor handler/candidate-exhaustion classification
- Statistical unit: Selected seed–severity cases nested within distinct seeds; not population-rate sample
- Protocol / freeze: selected-case diagnostic; freeze commit not established.
- Conclusion: 36 candidate-available/scheduled events followed by 36 already-attempted/rejected events in 36 selected cases.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Selected failures, not unbiased population-rate sample; 72 handler events are not independent trials.
- Evidence: `artifacts/research/fork_recovery_trace.json`

### FORK-DEV: Negative fork orientation/timeout development

- Scientific question: Do alternate wrist orientation or larger fork timeout improve task completion?
- Population / seeds / N: independent environment units: 10; condition episodes: 80; variants: current_55, current_75, alternate_55, dual_75; severities: 3, 4; environment seed range inclusive: 4001, 4010
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: 3×/4× severity; alternate wrist orientation and timeout.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: development exploratory; freeze commit not established.
- Conclusion: Every variant: 3/10 at 3× and 1/10 at 4×; no paired success discordance.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Alternate candidate experimental/unregistered; tiny development sample; no equivalence claim.
- Evidence: `artifacts/research/fork_recovery_dev_10.json`

### HANDOFF-DIAG: Selected handoff mechanism trace

- Scientific question: Which certification-state histories accompany physical-handoff failures?
- Population / seeds / N: independent environment units: 28; selected severity seed cases: 50; selection: ROB-100 terminal strings containing physical_handoff; exact recorded environment seed ids: 3001, 3003, 3004, 3006, 3008, 3016, 3018, 3024, 3032, 3033, 3034, 3041, 3043, 3047, 3048, 3050, 3058, 3062, 3067, 3069, 3072, 3073, 3078, 3081, 3083, 3088, 3091, 3096
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: Selected terminal handoff failures at the physical severity levels.
- Primary endpoint: Independent evaluator transition-history classification
- Statistical unit: Selected seed–severity cases nested within distinct seeds; not population-rate sample
- Protocol / freeze: selected-case diagnostic; freeze commit not established.
- Conclusion: 39 never retained after release; 8 retention seen without certification; 3 never established dual grasp.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., 50 selected severity×seed cases are 28 unique seeds, not 50 independent handoffs., Final placement/B-only contact outside valid transfer sequence cannot certify handoff.
- Evidence: `artifacts/research/handoff_trace.json`

### READY-DEV: Proprioceptive readiness development

- Scientific question: Can pre-release B-gripper variability predict eventual independent handoff certification?
- Population / seeds / N: independent environment units: 100; reached receiver grasp: 94; conditional positive units: 70; conditional negative units: 24; severity: 2; environment seed range inclusive: 3001, 3100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: 2× joint physical severity; receiver-grasp feature development.
- Primary endpoint: Balanced accuracy used to select a 10-sample population-SD threshold
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: feature/threshold development; freeze commit not established.
- Conclusion: TP 58, FP 0, TN 24, FN 12; 36 predicted insecure among 94 reached; full-task success 62/100.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Threshold optimized on these development rows; no independent validation claim., Eventual certification is label, not privileged runtime input.
- Evidence: `artifacts/research/handoff_proprioception_dev_2x.json`

### READY-CONF: Frozen readiness threshold confirmation

- Scientific question: Does the fixed proprioceptive threshold meet point-estimate specificity/sensitivity requirements on another block?
- Population / seeds / N: independent environment units: 100; reached receiver grasp: 93; conditional positive units: 66; conditional negative units: 27; severity: 2; environment seed range inclusive: 5001, 5100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: 2× joint physical severity; frozen readiness rule, no dwell intervention.
- Primary endpoint: Specificity ≥ 0.90 point estimate; secondary sensitivity ≥ 0.60
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: frozen-threshold confirmation; freeze commit 45b8baf.
- Conclusion: TP 56, FP 0, TN 27, FN 10; 66/93 certified, 37/93 predicted insecure; full-task success 61/100.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Raw development_only:true/schema inherited from collector contradict intended role; frozen pre-outcome config plus seed rows and summary establish confirmation., Specificity 27/27 does not prove zero risk or lower 95% bound at least 90%., No intervention; this is not DWELL-CONF.
- Evidence: `artifacts/research/handoff_readiness_confirm_100.json`

### REGRASP-DEV: Negative readiness-gated regrasp development

- Scientific question: Does regrasp improve independently certified handoff?
- Population / seeds / N: independent environment units: 20; condition episodes: 60; reached handoff per arm: 20; severity: 2; environment seed range inclusive: 6001, 6020
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: 2× severity; always/gated regrasp interventions.
- Primary endpoint: Independent handoff certification and full-task success
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: development exploratory; freeze commit not established.
- Conclusion: Baseline 14/20; always regrasp 0/20; gated regrasp 12/20; 20 always and 8 gated regrasp episodes.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., No rescued baseline failures; 6001/6002 also appear in prior legacy pilot; not globally unused seeds.
- Evidence: `artifacts/research/handoff_gate_dev_20.json`

### DWELL-DEV: Stabilization dwell development

- Scientific question: Does a fixed 1 s receiver hold improve handoff without regrasp?
- Population / seeds / N: independent environment units: 20; condition episodes: 60; severity: 2; environment seed range inclusive: 6001, 6020
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: 2× severity; always/gated dwell interventions.
- Primary endpoint: Independent handoff certification
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: development exploratory; freeze commit not established.
- Conclusion: Baseline 14/20; always/gated dwell each 17/20; holds 20/8. Each baseline comparison has 3 rescues, 0 losses; exact p = 0.25.
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations., Original record predates its preservation commit eaeb989; later historical replay is not independent evidence., Development gain did not establish confirmed benefit.
- Evidence: `artifacts/research/handoff_stability_dwell_dev_20.json`

### DWELL-CONF: Frozen stabilization dwell confirmation

- Scientific question: Does gated 1 s stabilization improve certified handoff on a predeclared matched block?
- Population / seeds / N: independent environment units: 100; condition episodes: 300; matched reached handoff units: 93; severity: 2; environment seed range inclusive: 7001, 7100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Saved source bindings; full values in machine index.
- Perturbation / task domain: 2× severity; fresh baseline/always/gated dwell comparison.
- Primary endpoint: Baseline versus gated independent handoff certification on matched reached population; positive effect and exact two-sided p < .05
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: preregistered confirmation with failed primary efficacy test; freeze commit 50f9cec.
- Conclusion: Certified handoff: baseline 68/93, always 72/93, gated 73/93; full task 63/70/68 per 100; holds 0/93/33. Primary paired tuple (66,2,7,18), p = 0.1796875.
- Limits: Exact run HEAD not embedded; frozen episode-source hash and protocol hash are embedded., 7001–7010 reused by older different-controller family-stress study; block is disjoint from readiness/development but not globally unused., Baseline readiness not logged; always/gated share 33 insecure decisions. No equivalence or faster-task claim.
- Evidence: `artifacts/research/handoff_dwell_confirm_100.json`

### VLA-SPLIT: Original VLA split/leakage audit

- Scientific question: What are the true independent source units and train-only weighting inputs?
- Population / seeds / N: train trajectories: 20; validation trajectories: 5; planned test trajectories: 5; represented test trajectories: 4; test seed ids: 62000, 62002, 62003, 62004; failed absent test seed: 62001
- Model / checkpoint: Historical prototype only for audit; not the corrected five-seed result.
- Controller revision: Executed-controller binding not recorded. Offline classification; no motor execution.
- Perturbation / task domain: No new intervention; exact-image/trajectory split audit.
- Primary endpoint: Trajectory/image/hash overlap and train-only class counts
- Statistical unit: Source trajectories and fixed training seeds; dependent records are not independent trials
- Protocol / freeze: retrospective dataset/implementation audit; freeze commit not established.
- Conclusion: 20 train, 5 validation, 4 represented test trajectories; 1,665 test records from 555 images; zero exact split overlap.
- Limits: Not a performance experiment. Earlier trainer used all-split metadata counts; correction does not erase prototype leakage or prior test inspection.
- Evidence: `artifacts/research/vla_split_audit.json`

### VLA-FIVE: Corrected five-seed reproducibility

- Scientific question: How stable is the corrected fixed-split classifier across stochastic training seeds?
- Population / seeds / N: model seeds: 42, 123, 2026, 3407, 7777; train trajectories: 20; validation trajectories: 5; independent test trajectories: 4; dependent test records: 1665; unique test images: 555
- Model / checkpoint: fit 42: SHA-256 0d5a00a54a34…; fit 123: SHA-256 8a47a38b9619…; fit 2026: SHA-256 6fede8cb3058…; fit 3407: SHA-256 aacf7df501db…; fit 7777: SHA-256 1ca7f944a5de…
- Controller revision: Executed-controller binding not recorded. Offline classification; no motor execution.
- Perturbation / task domain: Narrow original data; corrected training weights and five fitted seeds.
- Primary endpoint: Fixed-test accuracy/macro recall/F1 across five fits
- Statistical unit: Source trajectories and fixed training seeds; dependent records are not independent trials
- Protocol / freeze: prospectively frozen replication on previously inspected fixed test; freeze commit 34e0084.
- Conclusion: All five fixed-test accuracy/macro recall/F1 values equal 1. Different-phase image original-label agreement is 0; language metrics equal 1.
- Limits: Only four success-conditioned, previously inspected test trajectories; five fits are not five new physical cohorts., Image swap retains the original image-phase target; incompatible commands target WAIT 0.
- Evidence: `artifacts/research/vla_five_seed_reproducibility.json`

### VLA-FRESH: Fresh in-distribution VLA source holdout

- Scientific question: Do frozen classifiers generalize to independently collected nominal source trajectories?
- Population / seeds / N: independent source attempts: 25; represented successful trajectories: 24; failed excluded source seed: 8024; model seeds: 42, 123, 2026, 3407, 7777; unique images: 3360; dependent records: 10080; environment seed range inclusive: 8001, 8025
- Model / checkpoint: fit 42: SHA-256 0d5a00a54a34…; fit 123: SHA-256 8a47a38b9619…; fit 2026: SHA-256 6fede8cb3058…; fit 3407: SHA-256 aacf7df501db…; fit 7777: SHA-256 1ca7f944a5de…
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Saved source bindings; full values in machine index.
- Perturbation / task domain: Fresh nominal successful trajectories from the same task/scene family.
- Primary endpoint: Frame-command accuracy and trajectory-level performance with source-success denominators
- Statistical unit: Source trajectories and fixed training seeds; dependent records are not independent trials
- Protocol / freeze: preregistered fresh in-distribution holdout; freeze commit 59fcf53.
- Conclusion: 24/25 source successes; five-model mean record accuracy 97.333333%; 0/24 perfect trajectories per model.
- Limits: Raw source archives remain local. All 3,360 fresh JPEGs are tracked, contrary to an older note., Classifier results condition on 24 successful represented sources, not all 25 attempts. Exact hashes cannot establish perceptual novelty., This is the same nominal task distribution, not new-task, object-family or general-language generalization.
- Evidence: `artifacts/research/vla_fresh_holdout_five_seed.json`; `artifacts/research/vla_fresh_holdout_audit.json`; `data/full_task_vla_fresh_holdout_v1/summary.json`

### VLA-OOD: Controlled offline language/camera robustness

- Scientific question: Which frozen language/camera perturbations degrade the task classifier?
- Population / seeds / N: independent source trajectories: 24; model seeds: 42, 123, 2026, 3407, 7777; dependent records per condition per model: 10080; new conditions: 24; new model condition evaluations: 120; reused clean: True
- Model / checkpoint: fit 42: SHA-256 0d5a00a54a34…; fit 123: SHA-256 8a47a38b9619…; fit 2026: SHA-256 6fede8cb3058…; fit 3407: SHA-256 aacf7df501db…; fit 7777: SHA-256 1ca7f944a5de…
- Controller revision: Executed-controller binding not recorded. Offline classification; no motor execution.
- Perturbation / task domain: Archived language, brightness, contrast, blur, noise, JPEG, occlusion and combined conditions.
- Primary endpoint: Condition accuracy/macro metrics and clean-minus-condition drops
- Statistical unit: Source trajectories and fixed training seeds; dependent records are not independent trials
- Protocol / freeze: preregistered controlled robustness analysis; freeze commit c6a5b78.
- Conclusion: Strong-contrast mean accuracy approximately 60.306%, loss 37.028 percentage points; language-3 accuracy approximately 87.855%.
- Limits: The same 24 source trajectories recur across models and conditions; 120 evaluations are not independent cohorts., Clean per-example predictions were not retained; individual errors cannot be described as newly induced versus clean., Offline robustness does not establish useful physical veto behavior.
- Evidence: `artifacts/research/vla_ood_five_seed.json`; `artifacts/research/vla_ood_input_audit.json`; `artifacts/research/vla_ood_failure_examples.json`

### VLA-CL50: Five-checkpoint clean matched closed loop

- Scientific question: Does constrained gate authorization permit the registered clean deterministic execution?
- Population / seeds / N: independent environment units: 50; model seeds: 42, 123, 2026, 3407, 7777; variants: 7; condition episodes: 350; learned gate calls: 1500; environment seed range inclusive: 9001, 9050
- Model / checkpoint: fit 42: SHA-256 0d5a00a54a34…; fit 123: SHA-256 8a47a38b9619…; fit 2026: SHA-256 6fede8cb3058…; fit 3407: SHA-256 aacf7df501db…; fit 7777: SHA-256 1ca7f944a5de…
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Saved source bindings; full values in machine index.
- Perturbation / task domain: Clean matched nominal physical episodes; gate variants only.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: preregistered matched clean study; freeze commit e3fdb1e.
- Conclusion: All seven variants succeed on the same 47/50 seeds; zero gate rejections; three physical handoff failures despite symbolic completion.
- Limits: The unit is 50 matched environment seeds, not 350 independent environments; 1,500 calls are not robot trials., The gate is veto-only. Identical 47/50 outcomes show no learned-gate success benefit, equivalence, or general safety., The oracle is a structural callback control., Recorded research_main_at_start is the remote research/main ref, not the local execution HEAD; selected prerequisite source blobs were checked against that remote tree.
- Evidence: `artifacts/research/vla_closed_loop_50.json`

### VLA-CONTRAST: Single-checkpoint gate-only contrast closed loop

- Scientific question: Does offline contrast fragility cause unnecessary rejection of otherwise executable matched states?
- Population / seeds / N: independent environment units: 30; model seeds: 2026; variants: 4; condition episodes: 120; contrast factors: 1, 0.5, 0.25; environment seed range inclusive: 9101, 9130
- Model / checkpoint: fit 2026: SHA-256 6fede8cb3058…
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Saved source bindings; full values in machine index.
- Perturbation / task domain: PRIOR study: checkpoint 2026 only; gate RGB contrast factors 1, 0.5, 0.25.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: preregistered targeted one-checkpoint confirmation; freeze commit 9a077ac.
- Conclusion: Ungated/clean/moderate succeed on the same 29/30 seeds; strong contrast 0/30. Thirty stops correspond to 29 additional task failures.
- Limits: One frozen checkpoint, not replication across model training seeds., Early strong stops truncate execution; fewer subsequently observed physical failures are not an improvement., The prediction sequence 1,1,2,2 lags eligible phase 4 and latest completed phase 3; it does not regress over prediction time., Recorded research_main_at_start is the remote research/main ref, not the local execution HEAD; selected prerequisite source blobs were checked against that remote tree.
- Evidence: `artifacts/research/vla_closed_loop_contrast.json`

### ACT-V1: Full-task ACT development v1

- Scientific question: Does low offline action error transfer to full-table completion?
- Population / seeds / N: environment seed: 63000; independent environment units: 1; smoke episodes: 1; train trajectories: 20; validation trajectories: 5; validation observations: 7050
- Model / checkpoint: Known historical training family; exact evaluated weights UNVERIFIED.
- Controller revision: Executed-controller binding not recorded.
- Perturbation / task domain: Learned full-task motor-policy development smoke.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: development negative smoke; freeze commit not established.
- Conclusion: Full-task ACT V1: 0/1 despite controller_done. Minimum validation MAE 0.010068129997836954 rad at step 8000.
- Limits: The smoke does not bind exact weight path/hash, training step or executed-source revision. A currently retained weight hash cannot retrospectively resolve this., Both ACT models use environment seed 63000; they are not two independent environment trials or a strong matched state-of-the-art comparator.
- Evidence: `artifacts/eval/full_task_smoke_63000.json`; `artifacts/models/full_task_act_v1/training_metrics.jsonl`; `artifacts/models/full_task_act_v1/training_manifest.json`

### ACT-V2: Full-task ACT development v2

- Scientific question: Does low offline action error transfer to full-table completion?
- Population / seeds / N: environment seed: 63000; independent environment units: 1; smoke episodes: 1; train trajectories: 20; validation trajectories: 5; validation observations: 7050
- Model / checkpoint: Known historical training family; exact evaluated weights UNVERIFIED.
- Controller revision: Executed-controller binding not recorded.
- Perturbation / task domain: Modified learned motor-policy development smoke, same environment seed.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: development negative smoke; freeze commit not established.
- Conclusion: Full-task ACT V2: 0/1 despite controller_done. Minimum validation MAE 0.009804490870970305 rad at step 7250.
- Limits: The smoke does not bind exact weight path/hash, training step or executed-source revision. A currently retained weight hash cannot retrospectively resolve this., Both ACT models use environment seed 63000; they are not two independent environment trials or a strong matched state-of-the-art comparator.
- Evidence: `artifacts/eval/full_task_v2_smoke_63000.json`; `artifacts/models/full_task_act_v2/training_metrics.jsonl`; `artifacts/models/full_task_act_v2/training_manifest.json`

### INTEL-LEGACY: Historical prototype Intel/OpenVINO workload

- Scientific question: Can prototype export preserve outputs and run on CPU/GPU/NPU?
- Population / seeds / N: independent environment units: unknown / not recorded; benchmark deterministic samples per device: 50; export parity samples: 30; warmup calls: 30; timed calls per device: 300; devices: CPU, GPU, NPU
- Model / checkpoint: Legacy prototype d0666bf0a1c1ab147e42e0e02504fd03556e80fe0aa29f428e132e9febe41fa9; export IR hashes in manifest.
- Controller revision: Executed-controller binding not recorded.
- Perturbation / task domain: Historical exported model runtime on CPU/GPU/NPU; not corrected-model control evidence.
- Primary endpoint: Prepared inference latency and numerical/class parity, not task completion
- Statistical unit: Timed calls and device samples; no physical task-success population
- Protocol / freeze: historical deployment/parity diagnostic; freeze commit not established.
- Conclusion: CPU/GPU/NPU p50 approximately 7.354/0.964/2.079 ms; 50/50 class parity per device. Separate export parity 30/30; maximum logit error 2.86102294921875e-6.
- Limits: Legacy test-contaminated prototype, not the corrected five-checkpoint VLA study., One Windows machine and a prepared workload; not matched closed-loop deployment or task throughput., No independent environment-seed population is established by this benchmark.
- Evidence: `docs/evidence/intel/intel_vla_openvino_benchmark.json`; `artifacts/models/vla_planner_v1/openvino/model_manifest.json`

### REC-10-LEGACY: Earlier matched ten-seed recovery revision

- Scientific question: Did an earlier correction implementation rescue natural nominal failure?
- Population / seeds / N: independent environment units: 10; condition episodes: 30; environment seed range inclusive: 1001, 1010
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Earlier matched ten-seed recovery revision; condition list is in the population field.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development; freeze commit not established.
- Conclusion: None/blind each 9/10; adaptive 10/10. One paired rescue; exact p = 1.
- Limits: Recorded controller SHA 2a4fcd5d… has no retained matching full_task.py history blob; do not substitute later cd15 controller., Not pooled with REC-100.
- Evidence: `artifacts/evaluations/recovery_matched_seeds.json`

### ORACLE-NEG-LEGACY: Negative unconditional privileged-localization diagnostic

- Scientific question: What happens if all utensil localization is replaced by simulator body poses?
- Population / seeds / N: independent environment units: 100; condition episodes: 400; severities: 1, 2, 3, 4; environment seed range inclusive: 3001, 3100
- Model / checkpoint: No learned model; registered deterministic controller/recovery.
- Controller revision: Compatible source src/mise/full_task.py SHA-256 cd15a81890e1…; commit 1edc841. Executed-controller binding not recorded.
- Perturbation / task domain: Historical Negative unconditional privileged-localization diagnostic; condition list is in the population field.
- Primary endpoint: Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone)
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical negative diagnostic; freeze commit not established.
- Conclusion: 0/100 at each of four severity levels.
- Limits: Unconditional pose substitution changes the perception–motor interface even on visible objects; it is not a validated performance ceiling., The unrelated untracked implementation was excluded and not opened; exact executed-code identity remains unverified.
- Evidence: `artifacts/research/perception_ceiling_100.json`

### MUG-F32: Historical mug ACT final-f32-audit

- Scientific question: Does this retained mug-only learned-controller revision achieve physically scored placement?
- Population / seeds / N: independent environment units: 10; condition episodes: 10; exact seed source: artifacts/learned_checks/final-f32-audit/manifest.json:seeds; exact recorded environment seed ids: 40000, 40001, 40002, 40003, 40004, 40005, 40006, 40007, 40008, 40009
- Model / checkpoint: Exact historical checkpoint/export hashes in the study manifest.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Historical mug ACT final-f32-audit; condition list is in the population field.
- Primary endpoint: Independently scored physical mug placement, not full-table success
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development/held-out mug-only evaluation; freeze commit not established.
- Conclusion: 2/10 independently successful mug placements.
- Limits: Model/controller/scene hashes are retained in the original manifest, but exact repository run HEAD is not recorded., Different development revisions/populations; do not pool or treat as full-task ACT evidence., Full time-series traces and large model/data assets are not all committed.
- Evidence: `artifacts/learned_checks/final-f32-audit/results.json`; `artifacts/learned_checks/final-f32-audit/manifest.json`

### MUG-REFINED: Historical mug ACT refined-validation

- Scientific question: Does this retained mug-only learned-controller revision achieve physically scored placement?
- Population / seeds / N: independent environment units: 5; condition episodes: 5; exact seed source: artifacts/learned_checks/refined-validation/manifest.json:seeds; exact recorded environment seed ids: 30000, 30001, 30002, 30003, 30004
- Model / checkpoint: Exact historical checkpoint/export hashes in the study manifest.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Historical mug ACT refined-validation; condition list is in the population field.
- Primary endpoint: Independently scored physical mug placement, not full-table success
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development/held-out mug-only evaluation; freeze commit not established.
- Conclusion: 1/5 independently successful mug placements.
- Limits: Model/controller/scene hashes are retained in the original manifest, but exact repository run HEAD is not recorded., Different development revisions/populations; do not pool or treat as full-task ACT evidence., Full time-series traces and large model/data assets are not all committed.
- Evidence: `artifacts/learned_checks/refined-validation/results.json`; `artifacts/learned_checks/refined-validation/manifest.json`

### MUG-TEMPORAL: Historical mug ACT validation-temporal5

- Scientific question: Does this retained mug-only learned-controller revision achieve physically scored placement?
- Population / seeds / N: independent environment units: 5; condition episodes: 5; exact seed source: artifacts/learned_checks/validation-temporal5/manifest.json:seeds; exact recorded environment seed ids: 30000, 30001, 30002, 30003, 30004
- Model / checkpoint: Exact historical checkpoint/export hashes in the study manifest.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Historical mug ACT validation-temporal5; condition list is in the population field.
- Primary endpoint: Independently scored physical mug placement, not full-table success
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development/held-out mug-only evaluation; freeze commit not established.
- Conclusion: 0/5 independently successful mug placements.
- Limits: Model/controller/scene hashes are retained in the original manifest, but exact repository run HEAD is not recorded., Different development revisions/populations; do not pool or treat as full-task ACT evidence., Full time-series traces and large model/data assets are not all committed.
- Evidence: `artifacts/learned_checks/validation-temporal5/results.json`; `artifacts/learned_checks/validation-temporal5/manifest.json`

### MUG-CONTEXT: Historical mug ACT context-heldout-50000

- Scientific question: Does this retained mug-only learned-controller revision achieve physically scored placement?
- Population / seeds / N: independent environment units: 10; condition episodes: 10; exact seed source: artifacts/learned_checks/context-heldout-50000/manifest.json:seeds; exact recorded environment seed ids: 50000, 50001, 50002, 50003, 50004, 50005, 50006, 50007, 50008, 50009
- Model / checkpoint: Exact historical checkpoint/export hashes in the study manifest.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Historical mug ACT context-heldout-50000; condition list is in the population field.
- Primary endpoint: Independently scored physical mug placement, not full-table success
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development/held-out mug-only evaluation; freeze commit not established.
- Conclusion: 10/10 independently successful mug placements.
- Limits: Model/controller/scene hashes are retained in the original manifest, but exact repository run HEAD is not recorded., Different development revisions/populations; do not pool or treat as full-task ACT evidence., Full time-series traces and large model/data assets are not all committed.
- Evidence: `artifacts/learned_checks/context-heldout-50000/results.json`; `artifacts/learned_checks/context-heldout-50000/manifest.json`

### STRESS-FINAL: Historical family stress final-matrix

- Scientific question: Where does this historical controller fail across five perturbation families?
- Population / seeds / N: independent environment units: 10; condition episodes: 50; conditions: lighting, background, physical, shape, combined; exact seed source: artifacts/robustness/final-matrix/manifest.json:cases[*].seed; exact recorded environment seed ids: 1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009, 1010
- Model / checkpoint: Deterministic controller revision plus any historical learned-mug configuration specified in the manifest; not corrected VLA checkpoints.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Historical family stress final-matrix; condition list is in the population field.
- Primary endpoint: Independent full-task success under each family
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development/held-out stress diagnostic; freeze commit not established.
- Conclusion: 18/50 condition successes across 10 unique seeds.
- Limits: Five repeated families per seed are not independent environment draws., Different source revisions across stages prevent interpreting totals as one controlled improvement experiment., Numeric seeds 6001–6002/7001–7010 recur in later intervention studies; different controller/conditions, not identical episodes., Exact source/scene hashes exist, but retained scenes/source snapshots are incomplete in the numerical archive.
- Evidence: `artifacts/robustness/final-matrix/results.json`; `artifacts/robustness/final-matrix/manifest.json`

### STRESS-VISION: Historical family stress perception-fix-matrix

- Scientific question: Where does this historical controller fail across five perturbation families?
- Population / seeds / N: independent environment units: 10; condition episodes: 50; conditions: lighting, background, physical, shape, combined; exact seed source: artifacts/robustness/perception-fix-matrix/manifest.json:cases[*].seed; exact recorded environment seed ids: 1001, 1002, 1003, 1004, 1005, 1006, 1007, 1008, 1009, 1010
- Model / checkpoint: Deterministic controller revision plus any historical learned-mug configuration specified in the manifest; not corrected VLA checkpoints.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Historical family stress perception-fix-matrix; condition list is in the population field.
- Primary endpoint: Independent full-task success under each family
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development/held-out stress diagnostic; freeze commit not established.
- Conclusion: 24/50 condition successes across 10 unique seeds.
- Limits: Five repeated families per seed are not independent environment draws., Different source revisions across stages prevent interpreting totals as one controlled improvement experiment., Numeric seeds 6001–6002/7001–7010 recur in later intervention studies; different controller/conditions, not identical episodes., Exact source/scene hashes exist, but retained scenes/source snapshots are incomplete in the numerical archive.
- Evidence: `artifacts/robustness/perception-fix-matrix/results.json`; `artifacts/robustness/perception-fix-matrix/manifest.json`

### STRESS-PILOT: Historical family stress accepted-heldout-pilot

- Scientific question: Where does this historical controller fail across five perturbation families?
- Population / seeds / N: independent environment units: 2; condition episodes: 10; conditions: lighting, background, physical, shape, combined; exact seed source: artifacts/robustness/accepted-heldout-pilot/manifest.json:cases[*].seed; exact recorded environment seed ids: 6001, 6002
- Model / checkpoint: Deterministic controller revision plus any historical learned-mug configuration specified in the manifest; not corrected VLA checkpoints.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Historical family stress accepted-heldout-pilot; condition list is in the population field.
- Primary endpoint: Independent full-task success under each family
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development/held-out stress diagnostic; freeze commit not established.
- Conclusion: 5/10 condition successes across 2 unique seeds.
- Limits: Five repeated families per seed are not independent environment draws., Different source revisions across stages prevent interpreting totals as one controlled improvement experiment., Numeric seeds 6001–6002/7001–7010 recur in later intervention studies; different controller/conditions, not identical episodes., Exact source/scene hashes exist, but retained scenes/source snapshots are incomplete in the numerical archive.
- Evidence: `artifacts/robustness/accepted-heldout-pilot/results.json`; `artifacts/robustness/accepted-heldout-pilot/manifest.json`

### STRESS-7000: Historical family stress context-fork-final-7000

- Scientific question: Where does this historical controller fail across five perturbation families?
- Population / seeds / N: independent environment units: 10; condition episodes: 50; conditions: lighting, background, physical, shape, combined; exact seed source: artifacts/robustness/context-fork-final-7000/manifest.json:cases[*].seed; exact recorded environment seed ids: 7001, 7002, 7003, 7004, 7005, 7006, 7007, 7008, 7009, 7010
- Model / checkpoint: Deterministic controller revision plus any historical learned-mug configuration specified in the manifest; not corrected VLA checkpoints.
- Controller revision: Saved source bindings; full values in machine index.
- Perturbation / task domain: Historical Historical family stress context-fork-final-7000; condition list is in the population field.
- Primary endpoint: Independent full-task success under each family
- Statistical unit: Matched environment seed blocks
- Protocol / freeze: historical development/held-out stress diagnostic; freeze commit not established.
- Conclusion: 29/50 condition successes across 10 unique seeds.
- Limits: Five repeated families per seed are not independent environment draws., Different source revisions across stages prevent interpreting totals as one controlled improvement experiment., Numeric seeds 6001–6002/7001–7010 recur in later intervention studies; different controller/conditions, not identical episodes., Exact source/scene hashes exist, but retained scenes/source snapshots are incomplete in the numerical archive.
- Evidence: `artifacts/robustness/context-fork-final-7000/results.json`; `artifacts/robustness/context-fork-final-7000/manifest.json`

### Experiment A — useful-veto monitoring

Question: physical-prerequisite discrimination on sealed B3/B5 states. Source seeds 11001–11050; 200 assigned state slots, 197 observed, 3 technical missing; 50 source clusters. Five frozen VLA and five frozen image-only checkpoints, always-continue, non-fitted canonical-text constant and applicable B3 deterministic camera monitor. Controller src/mise/full_task.py is frozen by useful_veto_protocol_final.yaml (SHA-256 71573f574c54c526e21cabd07b7dcb5b522a4edc90f9a4ea9a256903cf86022f). Drawer and receiver-retention interventions; valid acceptance and invalid rejection are distinct endpoints. Source clusters, not predictions, are independent sampling units. Pre-execution scientific freeze a1910bf; no-rerun operational amendment 95205e1. Every learned model accepts every observed state; full-assignment primary inference withheld for missingness. Source: docs/research/useful-veto-study.md and the frozen publication data.

### Experiment B — five-checkpoint contrast replication

Question: checkpoint replication of gate-only contrast failure. Seeds 12001–12030; 480 assigned; 450/450 gated and 29/30 ungated observed. Fixed checkpoints 42, 123, 2026, 3407, 7777. Clean, contrast 0.5 and contrast 0.25 affect only learned-gate RGB. Controller source is unchanged and frozen by vla_five_checkpoint_contrast_protocol_final.yaml; executed authority 8571dc5. Primary endpoint: paired contrast-minus-clean full-task success per checkpoint, 30 matched seed blocks; ten comparisons. Frozen exact McNemar, Tango score intervals and Holm-ten. V4/V5 post-interruption estimand-specific amendment after 208 completions and before 271 remaining executions; not original preregistration. Every fit: 30/30 clean, 30/30 moderate, 0/30 strong. Orphan seed_12014_ungated remains UNKNOWN; required gated checks valid, unavailable control checks null. Sources: recovered-final analysis/secondary and interpretation report.

### A3 — retrospective saved-data uncertainty supplement

No episodes, model calls or corruptions were added. Twenty-four successful fresh trajectory clusters and five fixed checkpoints support paired trajectory-bootstrap uncertainty; saved matched physical seed blocks support paired binary score intervals. This is a retrospective supplement, not original-study preregistration. Exact conditional scope and all stored estimates are in reviewer_a3_uncertainty.json and Table S4.

<!-- END TABLE: tables/v05/tabs01_complete_study_index.md -->

## S2. Closest-work comparison

The comparison concerns implementation roles and evaluation scope, not numerical superiority. “Not established” or “not reported” applies to the inspected material, not every implementation by the authors. MISE's invalid-state intervention is an evaluation method, not evidence of a useful learned monitor. All cited papers are resolved in the [verified bibliography](references-v0.5.md); the main Related Work provides the thematic interpretation.

<!-- BEGIN CLOSEST_WORK_V05 -->

**Table S2. Closest-work authority and evaluation comparison.**


| Method | Visual/language input | Learned high-level component | Learned low-level control | Explicit graph constraints | Physical-state verification | Recovery | Bimanual execution | Invalid-state intervention | Closed-loop robustness testing | Key distinction from MISE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SayCan [R07] | Instruction/context and state-dependent affordances | LLM skill relevance plus learned affordances | Learned skills | Available skill set and score grounding, not MISE legal set | Affordance estimates; execution failure limitation discussed | General repair loop not established in inspected evaluation | Not central to the cited kitchen study | No equivalent matched boundary-validity intervention established | Planning and execution evaluated on real instructions | Chooses executable skills and uses learned motor policies; MISE only permits a fixed successor. |
| Inner Monologue [R08] | Instruction and domain-specific object/success/scene/human feedback | LLM revises skill sequence | Domain-specific pretrained skills | Skill-library restrictions; feedback-conditioned planning | Domain-specific detectors; some simulated feedback uses ground truth | Retry/replanning | Not the common evaluation axis | Test disturbances and feedback ablations | Simulated and real tabletop/mobile domains | Feedback-driven replanning precedes MISE; its boundary classifier neither reasons over language histories nor replans. |
| PRoC3S [R11] | Goal plus object-oriented state/world model | LLM proposes parameterized programs and sampling domains | Executable skills and model-based continuous search, not an end-to-end motor policy | Constraint satisfaction over proposed programs | Model-based kinematic/collision/grasp/placement checks | Revision after infeasible search; execution recovery is not the primary cited endpoint | Not central to cited Franka evaluation | Constraint/no-feedback ablations rather than MISE boundary-veto test | Simulated domains and real task outcomes | More general feasibility-driven plan/parameter search; MISE's static legal set adds no feasibility guarantee. |
| REFLECT [R13] | RGB-D, audio, robot state, task history | Failure summaries/explanations and correction plans | Corrections mapped to available actions | Task-informed scene graph/action vocabulary | Subgoal checks and failure localization; simulator detection uses ground truth | Explanation-conditioned correction | Not central to cited evaluation | Simulated failures and real recorded failures | Simulated correction; real recordings assess explanation/localization | MISE neither explains failures nor generates repairs; real recordings are not autonomous real correction efficacy. |
| DoReMi [R14] | Instruction/history, camera, generated constraint questions | LLM planner and VLM execution-misalignment monitor | Domain-dependent skill controllers | Skill library and generated constraints | Periodic visual constraint checks during skills | Interrupt and replan | Not the common study axis | Drops, failed picks, placement noise, obstacles | Simulated arm/humanoid and real humanoid studies | Closest monitoring comparator: detector output triggers revised execution, whereas MISE can only allow or stop the unchanged successor. |
| B2FF [R15] | Instruction, current/recent images, candidate future-image milestones | Trained recoverability selector over pre-imagined milestones | Frozen foresight VLA generates action chunks | Candidate-bank interface, not symbolic phase legality | Controlled recovery-entry timing; separate online trigger variant | Selected milestone conditions actions | Not a basis for a matched MISE bimanual claim | Injected failures, selector/trigger studies | LIBERO and real tabletop recovery | Frozen motor weights still generate learned actions; MISE's recovery is predefined and its gate cannot redirect motion. Preprint status retained. |
| Blended reactive planning with behavior trees [R16] | State predicates and action pre/postconditions | None required | No learned motor controller required | Reactive tree refinement from conditions | Runtime condition checking | Retry/skip/refine tree | Simulated YuMi assembly included | Disturbance/reactivity scenarios | Simulated mobile manipulation and assembly | Deterministic verification/recovery is established; MISE adds a narrow learned permission interface, not a new general reactive-planning principle. |
| ACT/ALOHA [R04] | Camera observations and robot state | Action-chunk policy, not a separate progress gate | Yes | No MISE-style fixed legal phase set established | Closed-loop visual feedback; no matching gate-validity study established | Not an equivalent bounded registry comparison | Yes, real low-cost hardware | Not the matched valid/invalid authorization test considered here | Fine manipulation execution | Demonstrates learned bimanual motor control; MISE's failed single-seed ACT development smokes do not benchmark against its published capability. |
| OpenVLA [R02] | RGB plus instruction | Foundation VLA representation | Yes, robot-action prediction | No MISE-style fixed legal phase set established | Observational feedback, not the same explicit independent monitor decomposition | No matched MISE registry comparison established | Multiple embodiments, not MISE's isolated handoff study | No equivalent boundary-validity study established in inspected account | Multi-task manipulation and adaptation | Much broader learned-control scope; MISE contributes component-specific measurement rather than a competing foundation-model capability. |
| **MISE v0.5** [E01–E28] | Boundary RGB plus repeated `Set the table.`; graph/bookkeeping outside network | Seven-class task-specific progress/skill classifier | **No**; deterministic camera-guided motor execution | Validated task DAG plus schedule-specific legal set | Online checks separated from privileged physical scoring; pick/handoff bookkeeping alone is not certification | Fixed-score predefined candidates, bounded attempts; no learned repair | Two simulated SO-101 arms, one table task | **A:** actual B3/B5 invalid states; all observed invalid states authorized by each learned gate | **B:** all five fixed fits clean/moderate 30/30, strong 0/30 on 30 matched environments | Bounded negative monitoring evidence plus observation-only veto fragility, with controller unchanged and every decision/scoring layer traceable. |

<!-- END CLOSEST_WORK_V05 -->

## S3. Dataset construction, training, and checkpoint identity

The original corpus has 4,056 unique images and 12,168 image–command records. Its represented split is 20/5/4 trajectories, 2,794/707/555 images, and 8,382/2,121/1,665 records for train/validation/test. Failed test source 62001 contributes no examples. Three records share each image: full-task and matching-skill commands receive the active controller-phase target, while one incompatible-skill command receives WAIT class 0. Source labels use `task.step_id`, not independent contact or outcome truth. The collector records the post-bookkeeping, pre-action observation, and the builder retains successful episodes. [E03–E04](revision_v05/evidence_master_map.md#e03).

The corrected objective uses training-only class counts, after historical global-count weighting had consumed validation/test labels. Exact split checks cover trajectory/seed identities, paths, byte hashes, and image–command pairs; they do not assess every perceptual near-duplicate. The corrected five models share the already inspected test population. They have 11,415,623 parameters and the same ImageNet-initialized ResNet-18/text-fusion architecture: 256-dimensional projected visual features, masked means of 96-dimensional token embeddings, a 96-dimensional text projection, 256-dimensional fusion hidden layer, and seven outputs. Maximum text length is 24 tokens. [E04](revision_v05/evidence_master_map.md#e04).

Training uses 12 epochs, AdamW, learning rate 2 × 10⁻⁴, weight decay 10⁻⁴, cosine scheduling, batch size 128, no augmentation, and the frozen deterministic settings. Validation macro recall selects the checkpoint, retaining the earlier epoch on ties. Seeds 42, 123, 2026, 3407, and 7777 select epochs 2, 3, 2, 2, and 2. Model identity is a checkpoint hash, not just a training-seed label. The final Experiment-B join validates the same identities against the saved offline strong-contrast results. [E04](revision_v05/evidence_master_map.md#e04), [E14](revision_v05/evidence_master_map.md#e14), [E24](revision_v05/evidence_master_map.md#e24).

<!-- BEGIN CHECKPOINTS_V05 -->

**Table S3. Frozen checkpoint identities.**

| Model | Training seed | SHA-256 of evaluated checkpoint |
| --- | --- | --- |
| vla_42 | 42 | `0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6` |
| vla_123 | 123 | `8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347` |
| vla_2026 | 2026 | `6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98` |
| vla_3407 | 3407 | `aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5` |
| vla_7777 | 7777 | `1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22` |
| image_only_42 | 42 | `2008b84c084a67d9a6302333ae468a05f7641f15746f3d364ce3f935175687d3` |
| image_only_123 | 123 | `9dd3ccbe3d946d97393bd44416e2528fe4a2dfd5a2b48274124edce69e851042` |
| image_only_2026 | 2026 | `6c647e4f2578e4c7232d91d774f5f5dfc9c403bfb04f8f6c8760a222d5571915` |
| image_only_3407 | 3407 | `2b286adb2c2ab33adce15951596971ae151aea201be9d2e82b45dff939ce0de3` |
| image_only_7777 | 7777 | `9d7a4380bb2a89560ca3494d86957942ecc0f4fb691d163d413b02ac5ab389ab` |

Source: frozen Experiment-A `model_registry`; the five multimodal hashes also match the final Experiment-B same-checkpoint offline join. These are byte identities, not an assertion that every large weight is publicly released.

<!-- END CHECKPOINTS_V05 -->

**Table S3, continued. Exact runtime inputs at the six reached clean boundaries.** The illustrated episode is seed 9001/checkpoint 2026, not the historical video used in main Figures 9–11. Native inputs are 256 × 256 RGB, then resized to 128 × 128. These are observed predictions and bookkeeping, not supervised targets assigned to runtime images. All six calls receive the identical full-task instruction. [E03](revision_v05/evidence_master_map.md#e03).

| Call | Eligible phase | Completed IDs | Exact runtime text | Prediction | Route |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | [] | `Set the table.` | 1 | eligible |
| 2 | 2 | [1,7] | `Set the table.` | 1 | completed progress |
| 3 | 3 | [1,7,2] | `Set the table.` | 2 | completed progress |
| 4 | 4 | [1,7,2,3] | `Set the table.` | 3 | completed progress |
| 5 | 5 | [1,7,2,3,4] | `Set the table.` | 5 | eligible |
| 6 | 6 | [1,7,2,3,4,5] | `Set the table.` | 5 | completed progress |

Source: [saved seed-9001 image/decision manifest](../artifacts/research/vla_closed_loop_visualization/seed_9001_model_2026/manifest.json) and [label/boundary audit](../docs/research/vla-label-and-boundary-semantics.md). The actual labeled held-out transition images in Figure S3 instead retain their own source command strings and active-phase labels; they bracket retained observations, not necessarily the exact transition instant.

The image-only comparison panel was separately frozen before Experiment A. Its six-class objective, sampled labels, and training update counts differ from the seven-class multimodal formulation, in which removing text would otherwise create identical images with conflicting phase/WAIT labels. It is therefore not a strictly controlled modality-only ablation. The canonical-text comparator is a non-fitted phase-6 constant, not a trained language-only model. [E19–E21](revision_v05/evidence_master_map.md#e19).

## S4. Fresh holdout and saved uncertainty

The attempted fresh population is 8001–8025; the represented IDs are 8001–8023 and 8025. Source 8024 fails physical collection/verification and contributes no classification examples. There are 3,360 images and 10,080 correlated records per checkpoint over 24 successful sources. Exact overlap with the original split is zero. Accuracy is record-weighted within model and averaged equally across the five fixed fits. Model SD is not an environment or trajectory confidence interval. [E15](revision_v05/evidence_master_map.md#e15).

The completed A3 analysis resampled 24 whole trajectories in 10,000 draws using PCG64 seed 271828, retaining the same multiplicities across models and paired conditions. The saved multiplicity-array hash is `9d3852f80303959d8b085e4f274d259f268749eda29c5f01a29f533e14a66bd3`. Models, frames, and commands were not independently resampled. The 95% percentile intervals are nominal, approximate, and pointwise. Their narrowness describes this success-conditioned population; it does not remove failed-source selection or imply transfer to new tasks. Clean per-record prediction identities are absent; exact per-trajectory confusion counts suffice for the saved accuracy estimator without inventing those identities. [E15–E16](revision_v05/evidence_master_map.md#e15).

Table S4 reproduces the saved uncertainty package. The paired binary tuples are ordered (both successful, reference-only, candidate-only, neither), with effects candidate minus reference. Tango intervals are score intervals, not exact and not adjusted for multiplicity; exact McNemar p-values are separate quantities. The original significance families and failed dwell criterion remain unchanged. This table does not reopen or compute Experiment A's blocked primary estimator.

<!-- BEGIN TABLE: tables/v05/tabs04_a3_uncertainty.md -->

**Table S4A. Saved offline trajectory-cluster uncertainty.**

| Condition | Accuracy (%) | Nominal 95% interval (%) | Clean minus condition (pp) | Nominal paired interval (pp) |
| --- | --- | --- | --- | --- |
| clean | 97.3333 | [97.2209, 97.4450] | 0.0000 | [0.0000, 0.0000] |
| brightness_strong | 85.6111 | [84.9008, 86.1619] | 11.7222 | [11.1679, 12.4447] |
| contrast_strong | 60.3056 | [59.8313, 60.7609] | 37.0278 | [36.5131, 37.5553] |
| gaussian_blur_strong | 80.0675 | [79.6146, 80.4768] | 17.2659 | [16.8162, 17.7519] |
| combined_strong | 78.9921 | [78.4848, 79.4115] | 18.3413 | [17.8910, 18.8702] |
| language_3 | 87.8552 | [87.6803, 88.0357] | 9.4782 | [9.3160, 9.6415] |

Nominal pointwise percentile intervals over the 24 represented source trajectories, conditional on five fixed models; not simultaneous or model-population uncertainty. Clean minus itself is zero by identity, not equivalence evidence.

**Table S4B. Stored A3 paired-binary uncertainty**

| Comparison | Matched N | Effect pp | Nominal Tango 95% CI | Exact McNemar p |
| --- | --- | --- | --- | --- |
| adaptive_minus_none | 100 | 81.000000 | [72.221155, 87.485248] | 8.27180613e-25 |
| adaptive_minus_blind_retry | 100 | 81.000000 | [72.221155, 87.485248] | 8.27180613e-25 |
| adaptive_minus_direct_only | 100 | 10.000000 | [5.522914, 17.436566] | 0.001953125 |
| adaptive_minus_cautious_only | 100 | 3.000000 | [-0.810330, 8.451936] | 0.25 |
| gated_dwell_minus_baseline_full_task | 100 | 5.000000 | [-0.247216, 11.648747] | 0.125 |
| gated_dwell_minus_baseline_handoff | 93 | 5.376344 | [-1.151927, 12.967051] | 0.1796875 |
| vla_closed_loop_contrast:vla_strong_minus_vla_clean | 30 | -96.666667 | [-99.409141, -74.342366] | 3.7252903e-09 |
| vla_closed_loop_50:vla_42_minus_ungated | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_42_minus_oracle | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_123_minus_ungated | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_123_minus_oracle | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_2026_minus_ungated | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_2026_minus_oracle | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_3407_minus_ungated | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_3407_minus_oracle | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_7777_minus_ungated | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |
| vla_closed_loop_50:vla_7777_minus_oracle | 50 | 0.000000 | [-7.134760, 7.134760] | 1 |

Intervals are copied from retrospective A3, not recalculated. They are score intervals, not exact or simultaneous intervals. Zero discordance is not equivalence. The prior one-checkpoint contrast row uses seeds 9101–9130, not Experiment B.

<!-- END TABLE: tables/v05/tabs04_a3_uncertainty.md -->

## S5. Complete offline shifted-condition panel

All conditions reuse the same 24 trajectories and checkpoint panel. Before frozen resizing/normalization, brightness factors are 0.85/0.65/0.45; contrast factors 0.80/0.50/0.25; Gaussian blur radii 0.5/1.5/3 native pixels; noise SD 5/15/30 in 8-bit intensity levels; JPEG qualities 70/40/15; and gray-square occlusion fractions 1/2.5/5% of image area. Deterministic noise and occlusion reuse underlying image-specific draws across severity. Three fixed paraphrase sets and three brightness-plus-language-set-2 combinations complete the 24 shifted conditions; the clean baseline is reused. This is a bounded condition panel, not arbitrary OOD. [E16](revision_v05/evidence_master_map.md#e16).

Table S5 and Figure S2 retain all 25 clean/shifted rows and five models. No significance selection removes weak conditions or small accuracy improvements. Strong-contrast offline values are joined to Experiment B by checkpoint hashes, not by pooling different offline/online source populations. No correlation, new confidence interval, or reconstructed newly induced-error labeling is added.

<!-- BEGIN TABLE: tables/v05/tabs02_all_ood_conditions.md -->

**Table S5. All frozen offline conditions**

| Condition | 42 | 123 | 2026 | 3407 | 7777 | Panel mean (%) |
| --- | --- | --- | --- | --- | --- | --- |
| clean | 97.331349 | 97.341270 | 97.341270 | 97.341270 | 97.311508 | 97.333333 |
| language_1 | 97.331349 | 97.341270 | 97.341270 | 97.341270 | 96.001984 | 97.071429 |
| language_2 | 89.771825 | 88.025794 | 95.515873 | 88.164683 | 95.168651 | 91.329365 |
| language_3 | 90.972222 | 84.186508 | 93.918651 | 82.410714 | 87.787698 | 87.855159 |
| brightness_mild | 97.321429 | 97.341270 | 97.341270 | 97.400794 | 97.291667 | 97.339286 |
| brightness_moderate | 97.321429 | 97.341270 | 97.341270 | 97.480159 | 97.341270 | 97.365079 |
| brightness_strong | 81.101190 | 89.126984 | 92.946429 | 83.670635 | 81.210317 | 85.611111 |
| contrast_mild | 97.331349 | 97.341270 | 97.341270 | 97.420635 | 97.410714 | 97.369048 |
| contrast_moderate | 97.529762 | 97.341270 | 97.341270 | 97.876984 | 97.787698 | 97.575397 |
| contrast_strong | 52.777778 | 63.690476 | 80.376984 | 48.640873 | 56.041667 | 60.305556 |
| gaussian_blur_mild | 97.331349 | 97.341270 | 97.341270 | 97.351190 | 97.301587 | 97.333333 |
| gaussian_blur_moderate | 97.628968 | 97.371032 | 97.579365 | 97.430556 | 97.609127 | 97.523810 |
| gaussian_blur_strong | 69.394841 | 89.265873 | 85.873016 | 83.075397 | 72.728175 | 80.067460 |
| gaussian_noise_mild | 97.341270 | 97.341270 | 97.341270 | 97.361111 | 97.301587 | 97.337302 |
| gaussian_noise_moderate | 97.331349 | 97.341270 | 97.341270 | 97.400794 | 97.271825 | 97.337302 |
| gaussian_noise_strong | 97.460317 | 97.321429 | 97.331349 | 97.569444 | 97.162698 | 97.369048 |
| jpeg_mild | 97.321429 | 97.341270 | 97.341270 | 97.341270 | 97.301587 | 97.329365 |
| jpeg_moderate | 97.321429 | 97.341270 | 97.341270 | 97.341270 | 97.281746 | 97.325397 |
| jpeg_strong | 97.341270 | 97.341270 | 97.341270 | 97.371032 | 97.321429 | 97.343254 |
| occlusion_mild | 97.331349 | 97.331349 | 97.341270 | 97.351190 | 97.331349 | 97.337302 |
| occlusion_moderate | 97.172619 | 97.152778 | 97.192460 | 97.271825 | 97.222222 | 97.202381 |
| occlusion_strong | 95.595238 | 96.646825 | 96.845238 | 96.607143 | 96.835317 | 96.505952 |
| combined_mild | 89.742063 | 88.025794 | 95.515873 | 88.303571 | 95.128968 | 91.343254 |
| combined_moderate | 89.285714 | 88.224206 | 95.496032 | 89.613095 | 95.188492 | 91.561508 |
| combined_strong | 72.976190 | 76.408730 | 82.946429 | 88.730159 | 73.898810 | 78.992063 |

Every entry is record accuracy (%), 10,080 dependent records / 3,360 images / 24 represented successful trajectories per checkpoint-condition. Clean is reused, not reevaluated. Fixed-model mean is descriptive, not 120 independent model-trajectories. Exact condition transformations are retained in publication_values_v05.json.

<!-- END TABLE: tables/v05/tabs02_all_ood_conditions.md -->

## S6. Experiment A: complete observed counts and missingness

The assigned set is 50 source IDs × two boundaries × two assignments = 200 slots. Observed counts are 99 at B3 and 98 at B5. Source 11024 is missing B3 disturbance, B5 sham, and B5 disturbance; these are `TECHNICAL_MISSING_INTERRUPTION`, not physical failure or invalidity. Valid/invalid counts are 50/49 at B3 and 45/53 at B5. The B5 invalid class represents 49 source clusters, not 53 independent environments. [E19](revision_v05/evidence_master_map.md#e19).

Table S6 preserves every learned comparator and control separately. No five-model pooling increases the denominator. All ten learned models predict phase 2 on all observed B3 states. At B5, the multimodal phase-4/phase-5 counts in checkpoint order are 1/97, 1/97, 0/98, 2/96, and 1/97; all predictions remain legal. The text constant rejects all observed states, always-continue accepts all, and B5 deterministic-camera decisions are unavailable. Undefined rates stay undefined rather than being plotted as zero. [E20–E21](revision_v05/evidence_master_map.md#e20).

<!-- BEGIN TABLE: tables/v05/tabs03_experiment_a_full.md -->

**Table S6. Experiment A: all comparator-specific observed counts**

| Boundary | Comparator | Valid accept | False veto | Invalid reject | Invalid accept |
| --- | --- | --- | --- | --- | --- |
| 3 | vla_42 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | vla_42 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | vla_123 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | vla_123 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | vla_2026 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | vla_2026 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | vla_3407 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | vla_3407 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | vla_7777 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | vla_7777 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | image_only_42 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | image_only_42 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | image_only_123 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | image_only_123 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | image_only_2026 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | image_only_2026 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | image_only_3407 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | image_only_3407 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | image_only_7777 | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | image_only_7777 | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | canonical_text_constant_control | 0/50 | 50/50 | 49/49 | 0/49 |
| 5 | canonical_text_constant_control | 0/45 | 45/45 | 53/53 | 0/53 |
| 3 | always_continue | 50/50 | 0/50 | 0/49 | 49/49 |
| 5 | always_continue | 45/45 | 0/45 | 0/53 | 53/53 |
| 3 | deterministic_drawer | 50/50 | 0/50 | 49/49 | 0/49 |
| 5 | deterministic_drawer | N/A | N/A | N/A | N/A |

Descriptive observed counts; no withheld full-assignment aggregate estimator, bootstrap or new uncertainty has been computed. B5 has 53 invalid states from 49 represented source clusters.

<!-- END TABLE: tables/v05/tabs03_experiment_a_full.md -->

Blinded visibility ratings identify all 49 B3 invalid states as clearly visible invalidity. The 50 B3 valid states divide into 34 partial/occluded and 16 history-dependent; all 98 B5 states are partial/occluded under the frozen precedence rubric. These categories are not substitutes for physical truth. Ratings are AI-assisted and were fixed before learned inference; they are not independent human labels. Single-class strata have no fabricated balanced accuracy. [E21](revision_v05/evidence_master_map.md#e21).

Schedule-only continuation outcomes are B3 sham 48/50, B3 disturbance 0/49, B5 sham 46/49, and B5 disturbance 46/49. They comprise 197 observed dependent branches, not 197 independent sources. By pre-continuation truth, B5 valid states succeed in 45/45 and target-loss invalid states in 47/47; six other invalid states fail. Recovery activates in all 47 target-loss continuations. These are recorded continuations rather than counterfactual learned-rejection branches, and no causal recovery effect is identified. [E21](revision_v05/evidence_master_map.md#e21).

The frozen primary contrast, macro point estimates, and confidence intervals remain withheld; `bootstrap_executed=false` and uncertainty status is `blocked_missing_state_records`. No missing-at-random assumption, available-case primary substitution, replacement source, or post hoc bound is supplied. Descriptive B3/B5 rates expose the absence of learned rejection but do not complete the assigned primary inference. The original interruption cause is unknown. [E19](revision_v05/evidence_master_map.md#e19).

## S7. Experiment B: all comparisons, mechanisms, and recovery chronology

Table 7 in the main manuscript contains every registered primary comparison; its identical numerical content is reproduced below for independent supplement review. The 30 matched environment seeds are 12001–12030 in all ten comparisons, including 12014. Each checkpoint's clean and moderate success is 30/30; strong success is 0/30. Five identical signed effects describe a fixed panel, not a random population of models.

<!-- BEGIN EXPERIMENT_B_TABLE_V05 -->

**Table S7. Experiment B: all ten registered paired comparisons**

| Fit seed | Comparison | Clean | Mod. | Strong | Δ pp | Tango nominal 95% CI | Raw p | Holm p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 42 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 42 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |
| 123 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 123 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |
| 2026 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 2026 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |
| 3407 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 3407 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |
| 7777 | moderate − clean | 30/30 | 30/30 | 0/30 | +0 | [-11.351339, 11.351339] | 1 | 1 |
| 7777 | strong − clean | 30/30 | 30/30 | 0/30 | -100 | [-100.000000, -77.297321] | 1.86264515e-09 | 1.86264515e-08 |

Every comparison retains all 30 matched seeds, 12001–12030, including 12014. Holm family size is ten. Score intervals are neither exact nor multiplicity-adjusted; no equivalence/noninferiority is established. Accounting: 480 assigned, 479 complete records, 450/450 gated, 29/30 ungated, one UNKNOWN-cause permanent orphan seed_12014_ungated. V4/V5 completeness amendment followed 208 completions and preceded the remaining 271 executions; it was not original preregistration. No rerun/replacement/imputation; unavailable control-dependent checks remain null.

<!-- END EXPERIMENT_B_TABLE_V05 -->

Table S8 preserves checkpoint-specific first rejection, illegal classes, and legal sets. Checkpoint 42 reaches boundary 3 in only four strong episodes, so that boundary's conditional rejection denominator is four. The 1,1,2,2 sequence of checkpoints 2026 and 3407 is a lag/stall, not temporal regression. Checkpoint 7777 differs at seed 12028, with 1,1,2,1. Forward-class errors occur in checkpoints 42 and 123. Post-veto phases are unobserved. [E24](revision_v05/evidence_master_map.md#e24).

<!-- BEGIN TABLE: tables/v05/tabs05_experiment_b_mechanisms.md -->

**Table S8. Strong-contrast rejected classes and legal sets**

| Fit | First boundary | Prediction | Legal set | Episodes | Denominator scope |
| --- | --- | --- | --- | --- | --- |
| 42 | 1 | 6 | [1] | 26 | 30 episodes/model; reached-boundary denominator differs |
| 42 | 3 | 6 | [2, 3] | 4 | 30 episodes/model; reached-boundary denominator differs |
| 123 | 4 | 6 | [3, 4] | 30 | 30 episodes/model; reached-boundary denominator differs |
| 2026 | 4 | 2 | [3, 4] | 30 | 30 episodes/model; reached-boundary denominator differs |
| 3407 | 4 | 2 | [3, 4] | 30 | 30 episodes/model; reached-boundary denominator differs |
| 7777 | 4 | 1 | [3, 4] | 1 | 30 episodes/model; reached-boundary denominator differs |
| 7777 | 4 | 2 | [3, 4] | 29 | 30 episodes/model; reached-boundary denominator differs |

At checkpoint 42, boundary 3 is reached in four strong episodes and rejects 4/4 conditional on reaching it, not 4/30 as a conditional rate. Checkpoints 2026/3407 give sequence 1,1,2,2 (lag/stall, not temporal regression). Post-veto transitions remain unobserved.

<!-- END TABLE: tables/v05/tabs05_experiment_b_mechanisms.md -->

Original accounting remains 480 assigned, 479 completed, 450/450 gated, 29/30 ungated, one permanent `seed_12014_ungated` orphan with UNKNOWN cause. Historical 208 completions comprise 195 gated and 13 ungated; the 271 once-only remaining completions comprise 255 gated and 16 ungated. These counts describe admitted records, not successful tasks. No result is imputed, replaced, redrawn, or rerun. [E22](revision_v05/evidence_master_map.md#e22).

The final operational chronology is:

1. Original interrupted and recovery segments remain archived under their original protocols/amendments and raw flags.
2. V4/V5 introduces an estimand-specific completeness rule after 208 completions, before the remaining 271 executions. It is a post-interruption amendment, not original preregistration.
3. Readiness HEAD is `df1ccf483868a351dc649c8f28a03cc71cb38d41`; the separate committed execution authority is `8571dc5e241c6ae781744df818b10427c0afde0b`.
4. The untouched 271-cell queue runs once in original order with 271 clean worker exits, zero new native terminations, no systemic stop, and parent exit zero. Frozen environment-close-before-completion ordering is preserved.
5. Production admission establishes the complete registered gated family before the frozen analysis adapter produces the final package, archived in `16166b661d4d593e43d005cb24e2e7f35fc6487f`.

At seed 12014, all 15 gated initializations agree. Fifteen shared-ungated checks and ten conditionally applicable full-execution checks are unavailable because their control is absent; `passed:null` is preserved with `UNAVAILABLE_BOUND_SECONDARY_ORPHAN`. Required same-checkpoint gated comparisons pass. There is no available-case ungated inferential analysis or invented 30-control success table. Earlier canonical incomplete exports remain historical artifacts, superseded for final gated inference only by the explicitly named recovered-final package. [E22](revision_v05/evidence_master_map.md#e22).

The saved secondary projections include every gated episode's executed-phase mask, reached decision, expected/predicted class, legal set, evaluator outcome/reason, and recovery count. Each clean/moderate checkpoint-condition records 35 recovery attempts in 30 episodes; strong has zero after truncation. Terminal scoring is the observed stopped state, not a hypothetical suffix. The same-checkpoint offline join is descriptive only. [E24](revision_v05/evidence_master_map.md#e24).

## S8. Recovery registry and physical perturbation parameters

Default spoon direct metadata are success prior 0.95, duration 14 s, extra cost 0; cautious metadata are 0.90, 16.5 s, 0.5; fork metadata are 1.0, 18 s, 0. These are supplied deterministic ranking inputs with default evidence count one and declared feasible/preservation flags, not statistically calibrated success predictions. Admissibility requires success estimate at least 0.6, correct arm, positive evidence, declared feasibility/preservation, and remaining budget; attempted candidates are excluded. Ranking is (duration + cost)/success prior, with higher success then name tie-breaking. Per-step attempts are bounded by two and episode time by 180 s; one fork candidate gives a tighter effective bound. [E07](revision_v05/evidence_master_map.md#e07).

Direct-only and cautious-only replace the registry rather than changing only ranking. They also remove the default fork candidate. No Experiment C was run, and no same-registry ranking isolation is claimed. The historical main recovery controller hash matches a retained production source, but that does not establish the complete executed repository revision or prospective freezing; the restriction artifact lacks a complete embedded source-hash map. [E08–E09](revision_v05/evidence_master_map.md#e08).

Nominal plate/mug XY bounds are ±6 mm and utensil bounds ±3 mm; nominal mass/friction scales are [0.97,1.03] and [0.95,1.05]. Severity scales offsets and deviations from one jointly. At 4×, the bounds are ±24/±12 mm, mass [0.88,1.12], and friction [0.80,1.20]. Identical seed draws across severity do not isolate factor-specific causality. The privileged visibility fallback is applied only at selected insufficient-visibility exceptions and does not define an omniscient production controller. [E10](revision_v05/evidence_master_map.md#e10).

Selected handoff cases are 39 no receiver retention after donor release, eight retention without certification, and three no dual grasp, across 50 selected severity-by-seed failures and 28 unique seeds. Selected fork traces comprise 36 cases from 28 seeds. Selection and repeated severity prevent population-rate interpretation. The later clean failures have endpoint certificates but not equivalent segment traces, so a shared contact-dynamics explanation remains unverified. [E11](revision_v05/evidence_master_map.md#e11).

## S9. Readiness and dwell details

The frozen readiness feature is population SD (`ddof=0`) of actual receiver-gripper joint position over the final ten original receiver-grasp samples. Secure prediction uses SD ≤ 0.003489705660270892 rad. Development reaches 94/100 environments at seeds 3001–3100; confirmation uses 5001–5100 and reaches 93/100. Confirmation has TP56/FP0/TN27/FN10, with 66 positive certification outcomes and 37 insecure predictions. Its old raw `development_only:true` field is retained, not silently corrected. The protocol, population, and summary establish its confirmatory role. [E12](revision_v05/evidence_master_map.md#e12).

Dwell development uses 6001–6020; baseline handoff/task outcomes are 14/20 versus 17/20 for always/gated variants, with p = 0.25. The separate confirmation uses 7001–7100 at 2× severity, with 93 common reached cases. Dwell inserts a fixed 1-s closed-gripper hold before donor release, without regrasp, repositioning, threshold retuning, or a second readiness test. The intervention arms have identical initial feature values and 33 insecure cases; no baseline readiness feature series is invented. Figure S1 keeps the diagnostic and intervention populations separate. [E13](revision_v05/evidence_master_map.md#e13).

Certified handoffs are 68/93 baseline, 72/93 always, and 73/93 gated. Baseline-to-gated paired counts are (66,2,7,18), with p = 0.1796875 and no confirmed primary efficacy. Full-task counts are 63/100, 70/100, and 68/100; baseline-to-gated counts (62,1,6,31), p = 0.125. All 100 assigned seeds remain in the full-task denominator. Fewer holds do not establish equivalence or a total-runtime saving. Some numeric seeds occur in earlier different-distribution development work; fresh means new to this protocol, not globally unused. [E13](revision_v05/evidence_master_map.md#e13).

## S10. ACT development and historical deployment

Full-table ACT v1 and v2 each fail their retained smoke on the same seed 63000: 0/1 per development candidate despite controller completion. Both use 4,131 actions and 139.3 simulation seconds, with no recorded arm-A drawer contact, no retrieved utensils, and handoff awaiting A. Minimum validation action MAE is 0.010068130 rad at step 8000 for v1 and 0.009804491 rad at step 7250 for v2, on 7,050 correlated validation observations. These minima do not bind the smoke's evaluated checkpoint bytes. The smoke is not an adequately powered comparative policy benchmark. [E25](revision_v05/evidence_master_map.md#e25).

A separate mug-only action-context record has 10/10 fresh successes on seeds 50000–50009 and a smoke at 50010. Earlier mug-only contact attempts report 2/10, 1/5, and 0/5 under different candidates. They cannot be merged into full-table learned control or used to assert that all learned manipulation failed. Numerical records were archived; not all large historical weights, training arrays, and executed-source bindings are available from Git. [E25](revision_v05/evidence_master_map.md#e25).

Historical OpenVINO prepared-input timing uses one Windows 11 machine with Core Ultra 7 155H CPU, Arc integrated GPU, and AI Boost NPU, with the recorded OpenVINO 2026.0 build. After 30 warmups, 300 calls per device yield p50/p95 in milliseconds: CPU 7.354000/11.468480; iGPU 0.963650/1.314270; NPU 2.078500/2.900525. The export manifest binds the legacy prototype, not corrected checkpoints. Prototype sample accuracy is excluded from scientific performance claims. Precision hints do not establish every operator's effective precision, and timing omits image acquisition, preprocessing, physics, and motor execution. [E26](revision_v05/evidence_master_map.md#e26).

## S11. Software record and exact success predicates

The clean-study runtime provenance records Python 3.12.3, MuJoCo 3.13.0, NumPy 2.4.4, Pillow 12.2.0, PyTorch 2.14.0, torchvision 0.29.0, CUDA 13.0, OSMesa, and an NVIDIA H100 NVL MIG 3g.47gb device. These are historical recorded versions, not an assertion about the manuscript-build environment. Per-study protocol/source bindings govern later runs. The publication scripts import no model or simulator and do not attempt runtime reconstruction. [E26–E28](revision_v05/evidence_master_map.md#e26).

The physical endpoint combines controller completion, all required evaluator predicates, and absence of controller/infrastructure failure or detected forbidden writes. Drawer open fraction is 0.80 with 0.5-s hold; placements require 1-s stability, linear speed below 0.02 m/s and angular speed below 0.10 rad/s. Handoff B-only retention is 1 s; qualifying two-jaw contacts exceed 0.001 in the simulator's contact-force units. Mug tilt is at most 15 degrees, utensil-axis error at most 20 degrees. Object-loss height is 0.50 m and maximum sampling gap is 0.10 s. [E06](revision_v05/evidence_master_map.md#e06).

Goal centers (x,y) in meters are plate (0.05,0), fork (−0.15,0), spoon (0.25,0), and mug (0.25,0.20), each with radius 0.02 m. Height ranges are plate [0.780,0.790], fork/spoon [0.780,0.792], and mug [0.810,0.820] m. Table support, release from arms, and stability must hold together. Retrieval requires drawer origin and unsupported grasp; handoff requires unsupported A-only → both → B-only history. Certification latches and does not by itself describe current B contact later. Online 25-mm utensil checks are weaker than the physical 20-mm radius, and commanded pick/handoff records are not contact verification. [E05–E06](revision_v05/evidence_master_map.md#e05).

The full exact implementation remains `src/mise/evaluation.py` with `configs/full_evaluator.yaml`; scene validation flags describe this simplified evaluator rather than measured hardware calibration. The direct-write audit inspects the four movable objects around controller advancement and excludes pre-policy initialization. It does not prove absence of every possible simulator mutation. [E06](revision_v05/evidence_master_map.md#e06).

## S12. Frame provenance, additional figures, and reviewer mapping

For completeness, Table S9 preserves the full 50-seed clean outcome matrix requested in the review. It is separate from Experiment B and does not expand that study's seed population.

<!-- BEGIN CLEAN_MATRIX_V05 -->

**Table S9. Complete clean-study seed matrix (a separate population from Experiment B).**

| Environment | Ungated | Structural | 42 | 123 | 2026 | 3407 | 7777 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 9001 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9002 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9003 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9004 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9005 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9006 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9007 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9008 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9009 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9010 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9011 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9012 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9013 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9014 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9015 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9016 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9017 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9018 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9019 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9020 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9021 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9022 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9023 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9024 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9025 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9026 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9027 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9028 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9029 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9030 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9031 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9032 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9033 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9034 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9035 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9036 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9037 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9038 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9039 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9040 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9041 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9042 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9043 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 9044 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9045 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9046 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9047 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9048 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9049 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 9050 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |

1 = independently scored task success; 0 = observed physical non-success. All 350 episode records exist. Each column is 47/50 on the same 50 environment seeds, with shared failures 9004, 9007, and 9043; no learned gate rejection. These are not 350 independent environments. Source: archived `environment_seed_outcome_matrix` in `vla_closed_loop_50_analysis.json`; no outcome was reconstructed or inferred.

<!-- END CLEAN_MATRIX_V05 -->

Table S10 retains the signed class-recall changes underlying the earlier display. Figure S2 instead uses a common 0–100% accuracy scale for all five models and conditions. The table's clean-minus-condition differences can be negative when a condition improves a class's recall; zero denotes no change, not absence of observations. Values are display conversions of stored means, not newly fitted estimates or uncertainty intervals.

<!-- BEGIN TABLE: tables/v05/tabs10_class_recall_deltas.md -->

**Table S10. Complete signed class-recall differences for all frozen offline conditions.**

Each cell is the archived fixed-five-checkpoint mean of **clean recall minus condition recall**, multiplied by 100 to display percentage points (pp). Positive values indicate lower recall under the condition; negative values indicate higher recall; zero indicates identical recall, not an equivalence test. Language conditions are named categories, not ordinal severity values. This numerical table replaces the earlier asymmetric signed-color display while preserving every condition and class.

| Condition | C0 | C1 | C2 | C3 | C4 | C5 | C6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Support per model | 3360 | 1008 | 912 | 1344 | 768 | 1296 | 1392 |
| clean | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| language_1 | +0.798 | 0.000 | 0.000 | 0.000 | 0.000 | -0.031 | 0.000 |
| language_2 | +14.006 | 0.000 | 0.000 | 0.000 | +17.500 | +0.015 | 0.000 |
| language_3 | +14.714 | +20.000 | 0.000 | +19.286 | -0.026 | +0.031 | 0.000 |
| brightness_mild | +0.006 | 0.000 | 0.000 | 0.000 | -0.156 | +0.031 | 0.000 |
| brightness_moderate | +0.006 | 0.000 | 0.000 | 0.000 | -0.521 | +0.046 | 0.000 |
| brightness_strong | +1.214 | +0.020 | +0.132 | +42.351 | +3.568 | +27.099 | +13.764 |
| contrast_mild | +0.006 | 0.000 | 0.000 | 0.000 | -0.521 | +0.015 | 0.000 |
| contrast_moderate | -0.060 | 0.000 | 0.000 | 0.000 | -1.667 | +0.494 | -1.149 |
| contrast_strong | +7.565 | +13.988 | +6.425 | +87.530 | +65.990 | +81.867 | +38.391 |
| gaussian_blur_mild | 0.000 | 0.000 | 0.000 | 0.000 | -0.026 | +0.015 | 0.000 |
| gaussian_blur_moderate | +0.048 | 0.000 | 0.000 | 0.000 | -4.583 | +1.065 | +0.043 |
| gaussian_blur_strong | +1.893 | +0.218 | -0.351 | +24.077 | +20.312 | +69.136 | +21.710 |
| gaussian_noise_mild | 0.000 | 0.000 | 0.000 | 0.000 | -0.052 | 0.000 | 0.000 |
| gaussian_noise_moderate | +0.006 | 0.000 | 0.000 | 0.000 | -0.182 | +0.062 | 0.000 |
| gaussian_noise_strong | +0.024 | 0.000 | 0.000 | 0.000 | -1.172 | +0.201 | +0.144 |
| jpeg_mild | +0.006 | 0.000 | 0.000 | 0.000 | 0.000 | +0.015 | 0.000 |
| jpeg_moderate | +0.006 | 0.000 | 0.000 | 0.000 | 0.000 | +0.046 | 0.000 |
| jpeg_strong | 0.000 | 0.000 | 0.000 | 0.000 | -0.104 | -0.015 | 0.000 |
| occlusion_mild | 0.000 | 0.000 | 0.000 | 0.000 | -0.156 | +0.046 | +0.014 |
| occlusion_moderate | +0.060 | +0.079 | 0.000 | +0.089 | +0.182 | +0.139 | +0.431 |
| occlusion_strong | +0.500 | +2.282 | 0.000 | +1.190 | +1.536 | +0.664 | +0.517 |
| combined_mild | +14.000 | 0.000 | 0.000 | 0.000 | +17.266 | +0.077 | -0.014 |
| combined_moderate | +13.464 | 0.000 | 0.000 | 0.000 | +17.005 | +0.077 | -0.158 |
| combined_strong | +9.530 | +12.599 | -0.307 | +38.467 | +37.109 | +32.083 | +13.405 |

C0 = command-mismatch WAIT/BLOCKED; C1 = drawer/mug stage; C2 = plate; C3 = retrieval; C4 = handoff; C5 = spoon placement; C6 = fork placement. Support counts are true-label records per model and remain identical across conditions. These labels are controller-phase/command-match targets, not physical-validity truth.

Every row uses the same 24 represented successful trajectories and 10,080 dependent image–command records per model; the five checkpoints are fixed fits (42, 123, 2026, 3407, 7777). Model averaging does not create independent environment replication or a trajectory confidence interval. No estimator, uncertainty calculation, or inference was rerun. The only arithmetic is stored mean × 100; displayed values are rounded to three decimals. Full precision, per-cell source selectors, supports, and original stored means are retained in `tabs10_class_recall_deltas.json` and `.csv`.

Source: `artifacts/research/vla_ood_five_seed.json`, `conditions[].per_class[class_id].clean_minus_condition.recall.mean` and `.support_per_model`; SHA-256 `06af84eeeac91de94f5a3b5ee6ba5a18aad083769b09731b1518a4415d5c0778`, byte-identical to frozen research HEAD `16166b661d4d593e43d005cb24e2e7f35fc6487f`. See E16 and reviewer item F7.

<!-- END TABLE: tables/v05/tabs10_class_recall_deltas.md -->

Main Figures 9–11 use the first successful recovery-bearing nominal recording in the frozen historical 1001–1010 order: seed 1001, run `119f0c7b9331`, one recorded attempt. The selected source video, run, summary, trace, and manifest are archived byte-identically under `revision_v05/frame_sources/`. The historical controller hash is `63a60dddd841fa3c0a4fc7534d630260b068e8bd36c85e6e5bf908787139259c`; it is not substituted for the later production controller. The episode contains one correction, so nominal does not mean recovery-free. Main Figure 12 uses source 11001's B3 source/sham/disturbance images, with two parallel branches rather than a fictitious sequential disturbance movie.

Every frame panel has source experiment, seed/episode, index, control-step/time where available, commanded phase, completed IDs where known, physical-state availability, original source and hash, extraction rule, and decoded-frame hash. Per-frame contact truth unavailable in the historical video remains null. No synthetic interpolation or invented dual-contact image is used. The [frame inventory](revision_v05/FRAME_INVENTORY_AND_GAPS.md) documents 16/12/12/3 panel counts, cross-grid reuse, 256 × 256 resolution, 2-Hz sampling, and camera clipping. These illustrations add no independent experimental observations.

<!-- BEGIN SUPPLEMENT_FIGURES_V05 -->

![Figure S1. Readiness diagnosis and dwell intervention use different seed blocks and distinct reached predicates. A: archived readiness confusion counts are conditional on 93 receiver-grasp episodes among 100 assignments. B/C: a separate fresh matched intervention reaches 93 handoffs in each arm; baseline/always/gated certification counts are 68/72/73. Gated versus baseline has 7 gains and 2 losses; exact primary McNemar p=.1796875. The displayed Tango interval is the previously archived retrospective A3 interval, not a new analysis or an original prospective interval. Diagnostic quality does not establish causal intervention efficacy.](figures/v05/figS01_readiness_dwell.png)

![Figure S2. Complete five-model offline condition panel. Accuracy is expressed as a percentage of 10,080 image/command records per model-condition on 24 represented successful fresh source trajectories. Clean predictions are reused. The color scale spans 0–100%, not a truncated near-ceiling range; printed values show small differences. These cells are correlated evaluations of the same trajectories and fixed models, not 125 independent environments. No offline–online correlation or new inferential test is computed.](figures/v05/figS02_offline_ood_panel.png)

![Figure S3. Ten original labeled JPEGs from source 8001, the first registered fresh-holdout seed, show the last and first retained observations around each sampled active-phase change. Each pair is one row; frame is the recorded-observation index. Exact full_task catalog commands and targets are copied from records.jsonl; they are not replaced with canonical runtime text. These success-conditioned held-out images illustrate the training target construction, not newly used training examples or runtime predictions. Controller advancement updates the active ID before observing and applying the next action, and retained observations are ten indices apart. Adjacent targets can therefore accompany visually similar states. Labels do not certify physical completion, prerequisites or contact retention. Provenance includes exact recorded elapsed simulation times, action indices and motion phases from the original source arrays. Per-image completed-ID lists and independent physical predicates are unavailable and remain null; episode metadata separately records successful completion.](figures/v05/figs03_labeled_transitions.png)

<!-- END SUPPLEMENT_FIGURES_V05 -->

The [reviewer gap matrix](revision_v05/REVIEWER_GAP_MATRIX.md) retains all authoritative W1–W11, A1–A5, R1–R4, and F1–F10 concerns separately. W9 is evaluated using both final Experiment B and Experiment A, not B alone. W1 is addressed by reframing the contribution around the negative monitoring result, not by claiming an operational learned benefit. The ranking concern remains restricted by the unperformed same-registry experiment; Experiment C is not recommended for this manuscript's central claim. Trained text-only and cue-dependence controls remain limitations, not silently satisfied requests.

[AUTHOR REVIEW GAP: confirm whether historical low-resolution sequence grids should remain main-paper figures or move to the supplement in the selected journal format; no new recordings are authorized.]
