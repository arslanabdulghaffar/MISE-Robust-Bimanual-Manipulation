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
