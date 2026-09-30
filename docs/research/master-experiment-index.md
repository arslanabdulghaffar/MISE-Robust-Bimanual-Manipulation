# Master experiment index

This index reconciles **31 existing studies/audits** at frozen research HEAD `197c9683b9524186e460f618b81f9af82d739288`. It introduces no new experimental result. The [machine-readable index](../../artifacts/research/master_experiment_index.json) contains full source SHA-256 values, 110 source records, exact stored seed sets, endpoint and version fields, retained Git histories, and explicit unknowns. All 110 indexed file bytes were checked against that frozen Git tree; no mismatch was found. Model identities below are read from retained provenance, not obtained by loading checkpoints.

This is a study map, not a pooled sample or a new statistical analysis. Environment seeds are the independent units for matched physical studies. Source trajectories and fitted-model seeds are separate dimensions for offline classifiers. Frames, command variants, gate calls, severity conditions and selected handler events do not create independent physical trials.

## Commit meanings and archival limits

A **recorded local execution/start HEAD**, a **recorded remote HEAD**, a **source blob's matching commit**, a **protocol freeze**, and a **result archive commit** are different facts. This index never replaces an unknown run HEAD with a later archive commit. Git dates and saved timestamps support the documented chronology; they are not external notarization of push/run order. Prospective status is claimed only where a relevant retained pre-outcome freeze is established.

The retrospective numerical archive `d9b0291` (2026-09-29 23:21:25 UTC) preserved 78 existing text files, 3,357,479 bytes. It resolves former local-only numerical accessibility; it does not recover every historical executed source revision, checkpoint-to-smoke binding, model weight, scene, or raw NPZ asset. See the [archive inventory](paper-evidence-archive.md) and [archive manifest](../../artifacts/research/paper_evidence_archive_manifest.json). Six unrelated pre-existing personal/untracked files were not opened, hashed or used as provenance.

The baseline/recovery/registry/severity saved creation times precede initial journal protocol/script commit `c026d68` (2026-09-18 20:15:36 UTC). Their matched designs remain interpretable, but they must not be retrospectively called preregistered confirmation.

## Similar numbers, different populations

| Retained result | Study and independent population | Version/interpretation |
| --- | --- | --- |
| 96/100 | REC-100 adaptive, seeds 2001–2100 | Historical registered-recovery comparison; no learned gate |
| 91/100 | ROB-100 at 1×, seeds 3001–3100 | Different seed block from REC-100; not a contradictory recount |
| 47/50 | VLA-CL50, seeds 9001–9050 | Same outcome in all seven matched arms; no demonstrated clean gate benefit |
| 29/30 | VLA-CONTRAST ungated/clean/moderate, seeds 9101–9130 | Different block, one checkpoint; strong contrast stops all 30 and adds 29 failures |
| 66/93; 37 insecure | READY-CONF, seeds 5001–5100 | Diagnostic prediction of eventual certification, no intervention |
| 68/93 baseline; 33 gated holds | DWELL-CONF, seeds 7001–7100 | Separate physical intervention comparison; baseline readiness was not logged |

The [readiness/dwell reconciliation](readiness-dwell-provenance-reconciliation.md) preserves the genuine `development_only: true` raw metadata anomaly in READY-CONF, distinguishes the two reached predicates, verifies the threshold rule, and reports failed dwell efficacy (exact primary p = 0.1796875). No AUC is introduced: its requested historical provenance remains unverified.

“Fresh” is not a global numeric-seed guarantee. Seeds 6001–6002 occur in STRESS-PILOT and later intervention development; 7001–7010 occur in STRESS-7000 and later dwell confirmation under different implementations/conditions. DWELL-CONF is disjoint from readiness and intervention-development blocks, not globally unused. Original/fresh VLA source blocks and later online blocks remain separately identified below.

## Dataset and corrected-checkpoint identity

| Dataset / scope | Representation and limits |
| --- | --- |
| Original `data/vla_planner_v1` | 29 successful represented sources out of 30 attempts: 20 train, 5 validation, 4 test. Test has 555 images/1,665 records. Earlier prototype inspected the same test and used all-split class counts; corrected weighting does not erase prior test use. |
| Fresh `data/vla_planner_fresh_holdout_v1` | 24/25 successful source attempts, 3,360 tracked JPEGs/10,080 records. Same nominal task distribution, not new tasks/object families/general instructions. Large original source arrays remain omitted from the numerical archive. |
| Online clean/contrast | New physical episodes from the frozen nominal scene constructor; 50-seed and 30-seed matched studies, not classifier training datasets. |
| Full-table ACT | Original 20 train/5 validation sources, 7,050 validation observations. Two same-seed negative smokes lack exact evaluated-weight binding. |
| Historical mug / family stress / Intel | Separate per-study manifests and implementations; not pooled into full-table ACT or corrected-VLA results. |

| Corrected model seed | SHA-256 from frozen structured provenance |
| --- | --- |
| 42 | `0d5a00a54a34c73baa373ac8a491be65e588c3ef61e09336182a87f4c5ed79c6` |
| 123 | `8a47a38b9619edcfbe1738d28d64a458766846740a0b141a550f880a33526347` |
| 2026 | `6fede8cb30588298448a30ed8f59c2d2c83d78039247492b4682a5d1c3647b98` |
| 3407 | `aacf7df501dbdc81e8308caf47fdf8a71f4d1ee63dac56800fb9805bbe67f5e5` |
| 7777 | `1ca7f944a5de83d89455aec0a09f9dbca40562ffa192935adcff7bfbf1934e22` |

Original record/metadata hashes are `15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82` / `41d004c068d78905ab3c8cf222205915a1da69962df5bb69f5aba6f7c2558e91`. Fresh record/metadata hashes are `7eae270a74a9a2accd1bab4c9f6c0be02cc812ef19fdac6cdd293652039fd1d5` / `45ed089a7dfcd34f009a6bca4d921bbd36dfd89c18bb7a6c4cfa2378f4457fcb`. The machine index retains exact split membership and source-manifest hashes.

## Study records

Each record supplies question, population/design, primary and secondary endpoints, frozen outcome, source/controller/model/dataset scope, run-versus-archive provenance, protocol chronology and artifact pointers. Full configuration hashes and per-file histories are in the JSON's `source_inventory`, `protocol_freeze.configuration_files` and `archive_provenance` fields.

### REC-100 — Matched registered recovery comparison

Does availability/use of registered camera-grounded correction rescue natural failures?

- Population/design: 100 matched environment seeds 2001–2100; three arms, 300 condition episodes. The separately saved adaptive baseline reuses this population. Status: historical matched exploratory.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Recovery attempts; Failure categories.
- Retained outcome: None 15/100; blind retry 15/100; default adaptive 96/100. Paired no-recovery or blind→adaptive: 15 both, 0 losses, 81 rescues, 4 neither.
- Controller/source: `scripts/evaluate_full_task.py` SHA-256 `daaff764373066aa7dc33fa26cb7e0f8b1e27285cab8fd0c556a18b8fd410e0c`; retained matching source commit(s) `a66b676`, `5b4eae9`. `src/mise/full_task.py` SHA-256 `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7`; retained matching source commit(s) `1edc841`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development. Configuration: [eval/research/baseline_100.yaml](../../eval/research/baseline_100.yaml)
- Raw results/manifests: [artifacts/research/recovery_comparison_100.json](../../artifacts/research/recovery_comparison_100.json); [artifacts/research/baseline_100.json](../../artifacts/research/baseline_100.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md); [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: [scripts/evaluate_recovery_comparison.py](../../scripts/evaluate_recovery_comparison.py); [scripts/evaluate_full_task.py](../../scripts/evaluate_full_task.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Creation times precede first retained journal-protocol/script commit c026d68; not retrospectively preregistered. baseline_100 duplicates the adaptive cohort, not 100 extra independent trials. VLA absent; ranking and registered-correction availability are not isolated.

### REG-100 — Whole recovery registry restrictions

How do direct-only and cautious-only registries compare with the default registry?

- Population/design: 100 matched seeds 2001–2100; two restricted-registry arms, 200 episodes, compared with the shared REC-100 adaptive reference. Status: historical matched exploratory.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Recovery attempts; Failure categories.
- Retained outcome: Direct-only 86/100; cautious-only 93/100; shared default reference 96/100.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development. Configuration: [eval/research/baseline_100.yaml](../../eval/research/baseline_100.yaml)
- Raw results/manifests: [artifacts/research/recovery_candidate_ablation_100.json](../../artifacts/research/recovery_candidate_ablation_100.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md); [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: [scripts/research_recovery_candidate_ablation.py](../../scripts/research_recovery_candidate_ablation.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Raw ablation lacks embedded source hashes. Restrictions replace whole registry, including removing default fork candidate: not a pure ranking ablation.

### ROB-100 — Joint physical severity study

How does performance vary under jointly scaled XY, mass and friction perturbations?

- Population/design: 100 matched seeds 3001–3100 at four jointly scaled severities; 400 condition episodes. Status: historical matched exploratory.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Exclusive terminal-failure taxonomy; Recovery attempts.
- Retained outcome: At 1×/2×/3×/4×: 91/62/31/12 full-task successes per 100 seeds.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `1faf922` (2026-09-18 21:48:40 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development. Configuration: [eval/research/robustness_100.yaml](../../eval/research/robustness_100.yaml)
- Raw results/manifests: [artifacts/research/robustness_severity_100.json](../../artifacts/research/robustness_severity_100.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md)
- Retained implementation context: [scripts/research_robustness_severity.py](../../scripts/research_robustness_severity.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Result creation predates initial journal-protocol commit; repeated conditions do not create 400 independent seeds. Different block from REC-100; 91/100 versus 96/100 is not a same-population inconsistency.

### VIS-100 — Visibility-exception fallback diagnostic

Does privileged localization at specific RGB-visibility exceptions rescue the saved severity failures?

- Population/design: The same 100 seeds 3001–3100 and four severity levels as ROB-100; 400 diagnostic episodes, paired to that reference. Status: privileged diagnostic exploratory.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Fallback episodes and calls; Downstream failure categories.
- Retained outcome: At 1×/2×/3×/4×: 91/62/31/12 successes; 0/4/26/41 fallback episodes and 0/4/37/60 calls. All success outcomes match ROB-100.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `677a81e` (2026-09-19 03:16:02 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development. Configuration: [eval/research/robustness_100.yaml](../../eval/research/robustness_100.yaml)
- Raw results/manifests: [artifacts/research/perception_visibility_ceiling_100.json](../../artifacts/research/perception_visibility_ceiling_100.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md)
- Retained implementation context: [scripts/research_perception_visibility_ceiling.py](../../scripts/research_perception_visibility_ceiling.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Not deployable perception or a general upper bound. No rescues does not imply vision is irrelevant or equivalence.

### FORK-DIAG — Selected fork-recovery mechanism trace

Why does fork recovery stop in selected visibility-fallback failures?

- Population/design: 36 selected severity–seed cases from 28 distinct seeds in 3001–3100; 72 handler events, not 72 independent trials. Status: selected-case diagnostic.
- Endpoints: primary — Recorded supervisor handler/candidate-exhaustion classification. Secondary — Attempt/budget/timeout diagnostic fields.
- Retained outcome: 36 candidate-available/scheduled events followed by 36 already-attempted/rejected events in 36 selected cases.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `7157260` (2026-09-19 12:22:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/research/fork_recovery_trace.json](../../artifacts/research/fork_recovery_trace.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md)
- Retained implementation context: [scripts/research_fork_recovery_trace.py](../../scripts/research_fork_recovery_trace.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Selected failures, not unbiased population-rate sample; 72 handler events are not independent trials.

### FORK-DEV — Negative fork orientation/timeout development

Do alternate wrist orientation or larger fork timeout improve task completion?

- Population/design: 10 matched seeds 4001–4010; four experimental variants at 3× and 4×, giving 80 condition episodes. Status: development exploratory.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Failure taxonomy; Candidate usage.
- Retained outcome: Every variant: 3/10 at 3× and 1/10 at 4×; no paired success discordance.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `ded780c` (2026-09-19 12:55:01 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/research/fork_recovery_dev_10.json](../../artifacts/research/fork_recovery_dev_10.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md)
- Retained implementation context: [scripts/research_fork_dual_orientation.py](../../scripts/research_fork_dual_orientation.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Alternate candidate experimental/unregistered; tiny development sample; no equivalence claim.

### HANDOFF-DIAG — Selected handoff mechanism trace

Which certification-state histories accompany physical-handoff failures?

- Population/design: 50 selected severity–seed cases from 28 distinct seeds in 3001–3100; selection on physical-handoff failure, not a population sample. Status: selected-case diagnostic.
- Endpoints: primary — Independent evaluator transition-history classification. Secondary — Contact-state traces; Symbolic completion.
- Retained outcome: 39 never retained after release; 8 retention seen without certification; 3 never established dual grasp.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `8168ed0` (2026-09-19 13:10:17 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/research/handoff_trace.json](../../artifacts/research/handoff_trace.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md)
- Retained implementation context: [scripts/research_handoff_trace.py](../../scripts/research_handoff_trace.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. 50 selected severity×seed cases are 28 unique seeds, not 50 independent handoffs. Final placement/B-only contact outside valid transfer sequence cannot certify handoff.

### READY-DEV — Proprioceptive readiness development

Can pre-release B-gripper variability predict eventual independent handoff certification?

- Population/design: 100 seeds 3001–3100 at 2×; 94 reached receiver grasp, 70 certified and 24 not certified. Status: feature/threshold development.
- Endpoints: primary — Balanced accuracy used to select a 10-sample population-SD threshold. Secondary — Sensitivity/specificity; Full-task outcomes.
- Retained outcome: TP 58, FP 0, TN 24, FN 12; 36 predicted insecure among 94 reached; full-task success 62/100.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `821d4bb` (2026-09-19 14:06:32 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development. Configuration: [eval/research/handoff_readiness_threshold.yaml](../../eval/research/handoff_readiness_threshold.yaml); [eval/research/robustness_100.yaml](../../eval/research/robustness_100.yaml)
- Raw results/manifests: [artifacts/research/handoff_proprioception_dev_2x.json](../../artifacts/research/handoff_proprioception_dev_2x.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md)
- Retained implementation context: [scripts/research_handoff_proprioception.py](../../scripts/research_handoff_proprioception.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Threshold optimized on these development rows; no independent validation claim. Eventual certification is label, not privileged runtime input.

### READY-CONF — Frozen readiness threshold confirmation

Does the fixed proprioceptive threshold meet point-estimate specificity/sensitivity requirements on another block?

- Population/design: 100 seeds 5001–5100 at 2×; 93 reached receiver grasp, 66 certified and 27 not certified. Status: frozen-threshold confirmation.
- Endpoints: primary — Specificity ≥ 0.90 point estimate; secondary sensitivity ≥ 0.60. Secondary — Confusion matrix; Wilson intervals; Full-task outcome.
- Retained outcome: TP 56, FP 0, TN 27, FN 10; 66/93 certified, 37/93 predicted insecure; full-task success 61/100.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `1717d0c` (2026-09-19 17:43:14 UTC).
- Protocol freeze: `45b8baf` (2026-09-19 14:15:52 UTC). Pre-outcome freeze supported by retained Git chronology and original study records/notes; protocol status is not treated as an independent timestamp. Configuration: [eval/research/handoff_readiness_threshold.yaml](../../eval/research/handoff_readiness_threshold.yaml); [eval/research/handoff_readiness_confirm_100.yaml](../../eval/research/handoff_readiness_confirm_100.yaml)
- Raw results/manifests: [artifacts/research/handoff_readiness_confirm_100.json](../../artifacts/research/handoff_readiness_confirm_100.json)
- Analysis/interpretation: [artifacts/research/handoff_readiness_confirm_summary.json](../../artifacts/research/handoff_readiness_confirm_summary.json); [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md)
- Retained implementation context: [scripts/research_handoff_proprioception.py](../../scripts/research_handoff_proprioception.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Raw development_only:true/schema inherited from collector contradict intended role; frozen pre-outcome config plus seed rows and summary establish confirmation. Specificity 27/27 does not prove zero risk or lower 95% bound at least 90%. No intervention; this is not DWELL-CONF.

### REGRASP-DEV — Negative readiness-gated regrasp development

Does regrasp improve independently certified handoff?

- Population/design: 20 matched seeds 6001–6020 at 2×; baseline, always and gated arms, 60 episodes. Status: development exploratory.
- Endpoints: primary — Independent handoff certification and full-task success. Secondary — Regrasp/gate-stop counts; Failure taxonomy.
- Retained outcome: Baseline 14/20; always regrasp 0/20; gated regrasp 12/20; 20 always and 8 gated regrasp episodes.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `88ab32f` (2026-09-19 22:09:09 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development. Configuration: [eval/research/handoff_gate_dev_20.yaml](../../eval/research/handoff_gate_dev_20.yaml); [eval/research/handoff_readiness_threshold.yaml](../../eval/research/handoff_readiness_threshold.yaml)
- Raw results/manifests: [artifacts/research/handoff_gate_dev_20.json](../../artifacts/research/handoff_gate_dev_20.json)
- Analysis/interpretation: [docs/research/paper-recovery-evidence-audit.md](../../docs/research/paper-recovery-evidence-audit.md)
- Retained implementation context: [scripts/research_handoff_readiness_gate.py](../../scripts/research_handoff_readiness_gate.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. No rescued baseline failures; 6001/6002 also appear in prior legacy pilot; not globally unused seeds.

### DWELL-DEV — Stabilization dwell development

Does a fixed 1 s receiver hold improve handoff without regrasp?

- Population/design: 20 matched seeds 6001–6020 at 2×; baseline, always and gated arms, 60 episodes. Status: development exploratory.
- Endpoints: primary — Independent handoff certification. Secondary — Full-task success; Intervention count; Timing.
- Retained outcome: Baseline 14/20; always/gated dwell each 17/20; holds 20/8. Each baseline comparison has 3 rescues, 0 losses; exact p = 0.25.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `eaeb989` (2026-09-28 07:50:42 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development. Configuration: [eval/research/handoff_gate_dev_20.yaml](../../eval/research/handoff_gate_dev_20.yaml); [eval/research/handoff_readiness_threshold.yaml](../../eval/research/handoff_readiness_threshold.yaml)
- Raw results/manifests: [artifacts/research/handoff_stability_dwell_dev_20.json](../../artifacts/research/handoff_stability_dwell_dev_20.json)
- Analysis/interpretation: [artifacts/research/handoff_stability_dwell_dev_20_analysis.json](../../artifacts/research/handoff_stability_dwell_dev_20_analysis.json); [docs/research/experiment-8c-dwell-development.md](../../docs/research/experiment-8c-dwell-development.md)
- Retained implementation context: [scripts/research_handoff_stability_dwell.py](../../scripts/research_handoff_stability_dwell.py); [scripts/analyze_handoff_stability_dwell.py](../../scripts/analyze_handoff_stability_dwell.py)
- Limits: Exact executed repository HEAD not recorded. Source/script Git availability and result archive commits are not execution attestations. Original record predates its preservation commit eaeb989; later historical replay is not independent evidence. Development gain did not establish confirmed benefit.

### DWELL-CONF — Frozen stabilization dwell confirmation

Does gated 1 s stabilization improve certified handoff on a predeclared matched block?

- Population/design: 100 matched seeds 7001–7100 at 2×; three arms, 300 episodes; primary conditioning on the same 93 reached cases in every arm, secondary full-task denominator 100. Status: preregistered confirmation with failed primary efficacy test.
- Endpoints: primary — Baseline versus gated independent handoff certification on matched reached population; positive effect and exact two-sided p < .05. Secondary — Full-task success on 100; Other paired comparisons; Holds; Timing; Recovery; Failures.
- Retained outcome: Certified handoff: baseline 68/93, always 72/93, gated 73/93; full task 63/70/68 per 100; holds 0/93/33. Primary paired tuple (66,2,7,18), p = 0.1796875.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. The retained result/protocol contains the source bindings itemized in the JSON.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `e37f0c9` (2026-09-28 08:59:23 UTC).
- Protocol freeze: `50f9cec` (2026-09-28 08:02:40 UTC). Pre-outcome freeze supported by retained Git chronology and original study records/notes; protocol status is not treated as an independent timestamp. Configuration: [eval/research/handoff_dwell_confirm_protocol.yaml](../../eval/research/handoff_dwell_confirm_protocol.yaml); [eval/research/handoff_dwell_confirm_100.yaml](../../eval/research/handoff_dwell_confirm_100.yaml); [eval/research/handoff_readiness_threshold.yaml](../../eval/research/handoff_readiness_threshold.yaml)
- Raw results/manifests: [artifacts/research/handoff_dwell_confirm_100.json](../../artifacts/research/handoff_dwell_confirm_100.json)
- Analysis/interpretation: [artifacts/research/handoff_dwell_confirm_100_analysis.json](../../artifacts/research/handoff_dwell_confirm_100_analysis.json); [docs/research/experiment-8c-dwell-confirmation.md](../../docs/research/experiment-8c-dwell-confirmation.md)
- Retained implementation context: [scripts/research_handoff_stability_dwell.py](../../scripts/research_handoff_stability_dwell.py); [scripts/run_handoff_dwell_confirmation.py](../../scripts/run_handoff_dwell_confirmation.py); [scripts/analyze_handoff_dwell_confirmation.py](../../scripts/analyze_handoff_dwell_confirmation.py)
- Limits: Exact run HEAD not embedded; frozen episode-source hash and protocol hash are embedded. 7001–7010 reused by older different-controller family-stress study; block is disjoint from readiness/development but not globally unused. Baseline readiness not logged; always/gated share 33 insecure decisions. No equivalence or faster-task claim.

### VLA-SPLIT — Original VLA split/leakage audit

What are the true independent source units and train-only weighting inputs?

- Population/design: 20 represented train, 5 validation and 4 test trajectories; test seeds 62000, 62002, 62003, 62004. Planned test seed 62001 failed and is absent from classifier examples. Status: retrospective dataset/implementation audit.
- Endpoints: primary — Trajectory/image/hash overlap and train-only class counts. Secondary — Prior test use; Success-conditioned data limits.
- Retained outcome: 20 train, 5 validation, 4 represented test trajectories; 1,665 test records from 555 images; zero exact split overlap.
- Controller/source: No controller executed during this classifier/audit stage. Refer to source-dataset provenance; do not assign the current controller hash retroactively to original demonstrations.
- Model/dataset: Historical prototype only for audit; not the corrected five-seed result. Dataset scope: original.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `e8150af` (2026-09-28 13:18:02 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development. Configuration: [eval/research/vla_reproducibility_five_seed_protocol.yaml](../../eval/research/vla_reproducibility_five_seed_protocol.yaml)
- Raw results/manifests: [artifacts/research/vla_split_audit.json](../../artifacts/research/vla_split_audit.json)
- Analysis/interpretation: [docs/research/vla-reproducibility-audit.md](../../docs/research/vla-reproducibility-audit.md)
- Retained implementation context: [scripts/audit_vla_planner_split.py](../../scripts/audit_vla_planner_split.py)
- Limits: Not a performance experiment. Earlier trainer used all-split metadata counts; correction does not erase prototype leakage or prior test inspection.

### VLA-FIVE — Corrected five-seed reproducibility

How stable is the corrected fixed-split classifier across stochastic training seeds?

- Population/design: Five fitted-model seeds 42, 123, 2026, 3407, 7777, all evaluated on the same four represented test trajectories, 555 images and 1,665 dependent image–command records. Status: prospectively frozen replication on previously inspected fixed test.
- Endpoints: primary — Fixed-test accuracy/macro recall/F1 across five fits. Secondary — Per-trajectory metrics; Modality interventions; Training/evaluation runtime.
- Retained outcome: All five fixed-test accuracy/macro recall/F1 values equal 1. Different-phase image original-label agreement is 0; language metrics equal 1.
- Controller/source: No controller executed during this classifier/audit stage. Refer to source-dataset provenance; do not assign the current controller hash retroactively to original demonstrations.
- Model/dataset: The five corrected checkpoint identities in the table above; no retraining or model loading in this audit. Dataset scope: original.
- Execution HEAD: `34e00840cabb73c7402631ddbd66b32210e350fe` (explicit original record; selector retained in JSON). First retained primary-result archive: `6a88fdd` (2026-09-28 14:38:14 UTC).
- Protocol freeze: `34e0084` (2026-09-28 14:14:02 UTC). Pre-outcome freeze supported by retained Git chronology and original study records/notes; protocol status is not treated as an independent timestamp. Configuration: [eval/research/vla_reproducibility_five_seed_protocol.yaml](../../eval/research/vla_reproducibility_five_seed_protocol.yaml)
- Raw results/manifests: [artifacts/research/vla_five_seed_reproducibility.json](../../artifacts/research/vla_five_seed_reproducibility.json)
- Analysis/interpretation: [docs/research/vla-five-seed-reproducibility.md](../../docs/research/vla-five-seed-reproducibility.md)
- Retained implementation context: [scripts/train_vla_planner.py](../../scripts/train_vla_planner.py); [scripts/evaluate_vla_planner_causal.py](../../scripts/evaluate_vla_planner_causal.py)
- Limits: Only four success-conditioned, previously inspected test trajectories; five fits are not five new physical cohorts. Image swap retains the original image-phase target; incompatible commands target WAIT 0.

### VLA-FRESH — Fresh in-distribution VLA source holdout

Do frozen classifiers generalize to independently collected nominal source trajectories?

- Population/design: 25 source attempts, environment seeds 8001–8025; seed 8024 failed, leaving 24 represented trajectories, 3,360 images and 10,080 dependent records. Five frozen fitted models share these sources. Status: preregistered fresh in-distribution holdout.
- Endpoints: primary — Frame-command accuracy and trajectory-level performance with source-success denominators. Secondary — Macro metrics; Modality diagnostics; Exact overlap audit; Runtime.
- Retained outcome: 24/25 source successes; five-model mean record accuracy 97.333333%; 0/24 perfect trajectories per model.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. The retained result/protocol contains the source bindings itemized in the JSON.
- Model/dataset: The five corrected checkpoint identities in the table below; no retraining or model loading in this audit. Dataset scope: fresh.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `7e57d3b` (2026-09-29 00:19:48 UTC).
- Protocol freeze: `59fcf53` (2026-09-28 14:46:01 UTC). Pre-outcome freeze supported by retained Git chronology and original study records/notes; protocol status is not treated as an independent timestamp. Configuration: [eval/research/vla_fresh_holdout_protocol.yaml](../../eval/research/vla_fresh_holdout_protocol.yaml)
- Raw results/manifests: [artifacts/research/vla_fresh_holdout_five_seed.json](../../artifacts/research/vla_fresh_holdout_five_seed.json); [artifacts/research/vla_fresh_holdout_audit.json](../../artifacts/research/vla_fresh_holdout_audit.json); [data/full_task_vla_fresh_holdout_v1/summary.json](../../data/full_task_vla_fresh_holdout_v1/summary.json)
- Analysis/interpretation: [docs/research/vla-fresh-holdout.md](../../docs/research/vla-fresh-holdout.md)
- Retained implementation context: [scripts/collect_vla_fresh_holdout.py](../../scripts/collect_vla_fresh_holdout.py); [scripts/audit_vla_fresh_holdout.py](../../scripts/audit_vla_fresh_holdout.py); [scripts/evaluate_vla_fresh_holdout.py](../../scripts/evaluate_vla_fresh_holdout.py); [scripts/analyze_vla_fresh_holdout.py](../../scripts/analyze_vla_fresh_holdout.py)
- Limits: Raw source archives remain local. All 3,360 fresh JPEGs are tracked, contrary to an older note. Classifier results condition on 24 successful represented sources, not all 25 attempts. Exact hashes cannot establish perceptual novelty. This is the same nominal task distribution, not new-task, object-family or general-language generalization.

### VLA-OOD — Controlled offline language/camera robustness

Which frozen language/camera perturbations degrade the task classifier?

- Population/design: The same 24 successful fresh source trajectories and five models; 24 new conditions, 120 model–condition evaluations, plus reused clean metrics. Status: preregistered controlled robustness analysis.
- Endpoints: primary — Condition accuracy/macro metrics and clean-minus-condition drops. Secondary — Per-class and trajectory losses; Shared errors; Runtime.
- Retained outcome: Strong-contrast mean accuracy approximately 60.306%, loss 37.028 percentage points; language-3 accuracy approximately 87.855%.
- Controller/source: No controller executed during this classifier/audit stage. Refer to source-dataset provenance; do not assign the current controller hash retroactively to original demonstrations.
- Model/dataset: The five corrected checkpoint identities in the table below; no retraining or model loading in this audit. Dataset scope: fresh.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `bfa24ed` (2026-09-29 01:00:52 UTC).
- Protocol freeze: `c6a5b78` (2026-09-29 00:46:33 UTC). Pre-outcome freeze supported by retained Git chronology and original study records/notes; protocol status is not treated as an independent timestamp. Configuration: [eval/research/vla_ood_protocol.yaml](../../eval/research/vla_ood_protocol.yaml); [eval/research/vla_ood_paraphrases.json](../../eval/research/vla_ood_paraphrases.json)
- Raw results/manifests: [artifacts/research/vla_ood_five_seed.json](../../artifacts/research/vla_ood_five_seed.json); [artifacts/research/vla_ood_input_audit.json](../../artifacts/research/vla_ood_input_audit.json); [artifacts/research/vla_ood_failure_examples.json](../../artifacts/research/vla_ood_failure_examples.json)
- Analysis/interpretation: [docs/research/vla-ood-robustness.md](../../docs/research/vla-ood-robustness.md)
- Retained implementation context: [scripts/evaluate_vla_ood.py](../../scripts/evaluate_vla_ood.py); [scripts/vla_ood_common.py](../../scripts/vla_ood_common.py); [scripts/analyze_vla_ood.py](../../scripts/analyze_vla_ood.py)
- Limits: The same 24 source trajectories recur across models and conditions; 120 evaluations are not independent cohorts. Clean per-example predictions were not retained; individual errors cannot be described as newly induced versus clean. Offline robustness does not establish useful physical veto behavior.

### VLA-CL50 — Five-checkpoint clean matched closed loop

Does constrained gate authorization permit the registered clean deterministic execution?

- Population/design: 50 matched environment seeds 9001–9050; ungated, structural oracle and five learned-gate variants, 350 episodes and 1,500 learned calls. Status: preregistered matched clean study.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Gate rejection/routes; Timing; Recovery; Physical/integrity failures.
- Retained outcome: All seven variants succeed on the same 47/50 seeds; zero gate rejections; three physical handoff failures despite symbolic completion.
- Controller/source: `src/mise/full_task.py` SHA-256 `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7`; retained matching source commit(s) `1edc841`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: The five corrected checkpoint identities in the table below; no retraining or model loading in this audit. Dataset scope: online_nominal.
- Execution HEAD: **Unknown / not explicitly recorded**. Recorded remote/freeze HEAD: `e3fdb1e99feaf3c88f15d7c005c044c08f0e8389` from `protocol_freeze.research_main_at_start`; the runner uses `git ls-remote research/main`, not `git rev-parse HEAD`, and checks selected local prerequisite blobs against that remote tree. First retained primary-result archive: `8e8de5e` (2026-09-29 04:51:11 UTC).
- Protocol freeze: `e3fdb1e` (2026-09-29 03:30:34 UTC). Pre-outcome freeze supported by retained Git chronology and original study records/notes; protocol status is not treated as an independent timestamp. Configuration: [eval/research/vla_closed_loop_50_protocol.yaml](../../eval/research/vla_closed_loop_50_protocol.yaml)
- Raw results/manifests: [artifacts/research/vla_closed_loop_50.json](../../artifacts/research/vla_closed_loop_50.json)
- Analysis/interpretation: [artifacts/research/vla_closed_loop_50_analysis.json](../../artifacts/research/vla_closed_loop_50_analysis.json); [artifacts/research/vla_closed_loop_final_audit.json](../../artifacts/research/vla_closed_loop_final_audit.json); [docs/research/vla-closed-loop-five-seed.md](../../docs/research/vla-closed-loop-five-seed.md)
- Retained implementation context: [scripts/run_vla_closed_loop_50.py](../../scripts/run_vla_closed_loop_50.py); [scripts/vla_closed_loop_support.py](../../scripts/vla_closed_loop_support.py); [scripts/analyze_vla_closed_loop_50.py](../../scripts/analyze_vla_closed_loop_50.py)
- Limits: The unit is 50 matched environment seeds, not 350 independent environments; 1,500 calls are not robot trials. The gate is veto-only. Identical 47/50 outcomes show no learned-gate success benefit, equivalence, or general safety. The oracle is a structural callback control. Recorded research_main_at_start is the remote research/main ref, not the local execution HEAD; selected prerequisite source blobs were checked against that remote tree.

### VLA-CONTRAST — Single-checkpoint gate-only contrast closed loop

Does offline contrast fragility cause unnecessary rejection of otherwise executable matched states?

- Population/design: 30 matched environment seeds 9101–9130; ungated, clean, contrast 0.5 and contrast 0.25, 120 episodes; only model seed 2026. Status: preregistered targeted one-checkpoint confirmation.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — First rejected boundary/legal set; Decision sequence; Matched execution-prefix isolation; Timing; Recovery.
- Retained outcome: Ungated/clean/moderate succeed on the same 29/30 seeds; strong contrast 0/30. Thirty stops correspond to 29 additional task failures.
- Controller/source: `src/mise/full_task.py` SHA-256 `cd15a81890e163b380a5ee48e888830a60fc9243e301a283e74a91aa749f83e7`; retained matching source commit(s) `1edc841`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Frozen model seed 2026, SHA-256 `6fede8cb…7b98` (full identity in the checkpoint table). Dataset scope: online_nominal.
- Execution HEAD: **Unknown / not explicitly recorded**. Recorded remote/freeze HEAD: `9a077acdbdb0e1d3cf416b651c193d55bba7f1a3` from `protocol_freeze.research_main_at_start`; the runner uses `git ls-remote research/main`, not `git rev-parse HEAD`, and checks selected local prerequisite blobs against that remote tree. First retained primary-result archive: `c8e921a` (2026-09-29 15:59:00 UTC).
- Protocol freeze: `9a077ac` (2026-09-29 15:30:40 UTC). Pre-outcome freeze supported by retained Git chronology and original study records/notes; protocol status is not treated as an independent timestamp. Configuration: [eval/research/vla_closed_loop_contrast_protocol.yaml](../../eval/research/vla_closed_loop_contrast_protocol.yaml)
- Raw results/manifests: [artifacts/research/vla_closed_loop_contrast.json](../../artifacts/research/vla_closed_loop_contrast.json)
- Analysis/interpretation: [artifacts/research/vla_closed_loop_contrast_analysis.json](../../artifacts/research/vla_closed_loop_contrast_analysis.json); [artifacts/research/vla_closed_loop_contrast_final_audit.json](../../artifacts/research/vla_closed_loop_contrast_final_audit.json); [docs/research/vla-closed-loop-contrast.md](../../docs/research/vla-closed-loop-contrast.md)
- Retained implementation context: [scripts/run_vla_closed_loop_contrast.py](../../scripts/run_vla_closed_loop_contrast.py); [scripts/vla_closed_loop_contrast_support.py](../../scripts/vla_closed_loop_contrast_support.py); [scripts/analyze_vla_closed_loop_contrast.py](../../scripts/analyze_vla_closed_loop_contrast.py)
- Limits: One frozen checkpoint, not replication across model training seeds. Early strong stops truncate execution; fewer subsequently observed physical failures are not an improvement. The prediction sequence 1,1,2,2 lags eligible phase 4 and latest completed phase 3; it does not regress over prediction time. Recorded research_main_at_start is the remote research/main ref, not the local execution HEAD; selected prerequisite source blobs were checked against that remote tree.

### ACT-V1 — Full-task ACT development v1

Does low offline action error transfer to full-table completion?

- Population/design: One full-table smoke at environment seed 63000. Training uses 20 source trajectories and validation 5 trajectories/7,050 observations. Status: development negative smoke.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Validation action MAE; Controller completion; Physical failure.
- Retained outcome: Full-task ACT V1: 0/1 despite controller_done. Minimum validation MAE 0.010068129997836954 rad at step 8000.
- Controller/source: Exact executed controller revision is not established; retained manifest/source identity fields, where available, are preserved in the JSON rather than substituted with the current controller.
- Model/dataset: Known historical training family; exact evaluated weights UNVERIFIED. Dataset scope: act_full_task_v1.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/eval/full_task_smoke_63000.json](../../artifacts/eval/full_task_smoke_63000.json); [artifacts/models/full_task_act_v1/training_metrics.jsonl](../../artifacts/models/full_task_act_v1/training_metrics.jsonl); [artifacts/models/full_task_act_v1/training_manifest.json](../../artifacts/models/full_task_act_v1/training_manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md); [artifacts/research/paper_evidence_archive_manifest.json](../../artifacts/research/paper_evidence_archive_manifest.json)
- Retained implementation context: No dedicated frozen file identified.
- Limits: The smoke does not bind exact weight path/hash, training step or executed-source revision. A currently retained weight hash cannot retrospectively resolve this. Both ACT models use environment seed 63000; they are not two independent environment trials or a strong matched state-of-the-art comparator.

### ACT-V2 — Full-task ACT development v2

Does low offline action error transfer to full-table completion?

- Population/design: One full-table smoke at the same environment seed 63000 as ACT-V1; not an independent second environment. Validation has 7,050 observations from five trajectories. Status: development negative smoke.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Validation action MAE; Controller completion; Physical failure.
- Retained outcome: Full-task ACT V2: 0/1 despite controller_done. Minimum validation MAE 0.009804490870970305 rad at step 7250.
- Controller/source: Exact executed controller revision is not established; retained manifest/source identity fields, where available, are preserved in the JSON rather than substituted with the current controller.
- Model/dataset: Known historical training family; exact evaluated weights UNVERIFIED. Dataset scope: act_full_task_v1.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/eval/full_task_v2_smoke_63000.json](../../artifacts/eval/full_task_v2_smoke_63000.json); [artifacts/models/full_task_act_v2/training_metrics.jsonl](../../artifacts/models/full_task_act_v2/training_metrics.jsonl); [artifacts/models/full_task_act_v2/training_manifest.json](../../artifacts/models/full_task_act_v2/training_manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md); [artifacts/research/paper_evidence_archive_manifest.json](../../artifacts/research/paper_evidence_archive_manifest.json)
- Retained implementation context: No dedicated frozen file identified.
- Limits: The smoke does not bind exact weight path/hash, training step or executed-source revision. A currently retained weight hash cannot retrospectively resolve this. Both ACT models use environment seed 63000; they are not two independent environment trials or a strong matched state-of-the-art comparator.

### INTEL-LEGACY — Historical prototype Intel/OpenVINO workload

Can prototype export preserve outputs and run on CPU/GPU/NPU?

- Population/design: One historical Windows machine; 50 deterministic parity samples/device, 30 warm-up and 300 timed calls/device; separate export parity uses 30 samples. No robot-trial population. Status: historical deployment/parity diagnostic.
- Endpoints: primary — Prepared inference latency and numerical/class parity, not task completion. Secondary — Device precision hints; IR/checkpoint identity.
- Retained outcome: CPU/GPU/NPU p50 approximately 7.354/0.964/2.079 ms; 50/50 class parity per device. Separate export parity 30/30; maximum logit error 2.86102294921875e-6.
- Controller/source: Exact executed controller revision is not established; retained manifest/source identity fields, where available, are preserved in the JSON rather than substituted with the current controller.
- Model/dataset: Legacy prototype d0666bf0a1c1ab147e42e0e02504fd03556e80fe0aa29f428e132e9febe41fa9; export IR hashes in manifest. Dataset scope: legacy_prototype.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d6c0184` (2026-09-16 12:59:31 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [docs/evidence/intel/intel_vla_openvino_benchmark.json](../../docs/evidence/intel/intel_vla_openvino_benchmark.json); [artifacts/models/vla_planner_v1/openvino/model_manifest.json](../../artifacts/models/vla_planner_v1/openvino/model_manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Legacy test-contaminated prototype, not the corrected five-checkpoint VLA study. One Windows machine and a prepared workload; not matched closed-loop deployment or task throughput. No independent environment-seed population is established by this benchmark.

### REC-10-LEGACY — Earlier matched ten-seed recovery revision

Did an earlier correction implementation rescue natural nominal failure?

- Population/design: 10 matched environment seeds 1001–1010; three arms, 30 condition episodes under an earlier controller revision. Status: historical development.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Recovery attempts.
- Retained outcome: None/blind each 9/10; adaptive 10/10. One paired rescue; exact p = 1.
- Controller/source: `scripts/evaluate_full_task.py` SHA-256 `227b05e91926d4132fda88bbfb0ec6a22a3a1af78f5d17dfd5d6cf3c0ef6dfd2`; retained matching source commit(s) `d467000`, `c5580ad`. `src/mise/full_task.py` SHA-256 `2a4fcd5d646764bffb780fef77cde99115bba63492743dac087070671699567c`; retained matching source commit(s) **none identified**. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/evaluations/recovery_matched_seeds.json](../../artifacts/evaluations/recovery_matched_seeds.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Recorded controller SHA 2a4fcd5d… has no retained matching full_task.py history blob; do not substitute later cd15 controller. Not pooled with REC-100.

### ORACLE-NEG-LEGACY — Negative unconditional privileged-localization diagnostic

What happens if all utensil localization is replaced by simulator body poses?

- Population/design: 100 seeds 3001–3100 at four severity levels, 400 episodes; unconditional privileged pose substitution, not the narrower VIS-100 fallback. Status: historical negative diagnostic.
- Endpoints: primary — Independent full-task success (controller completion plus physical evaluator; not symbolic completion alone). Secondary — Downstream kinematic failures.
- Retained outcome: 0/100 at each of four severity levels.
- Controller/source: Compatible shared production controller `full_task.py` SHA-256 `cd15a818…83e7`, source-change commit `1edc841`; study-specific collectors/subclasses are listed below. No direct executed-controller hash binding was located in this study's raw result.
- Model/dataset: No learned model; registered deterministic controller/recovery. Dataset scope: Physical simulation episodes; no classifier training dataset. Scene/randomization configuration and source identities are referenced below.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/research/perception_ceiling_100.json](../../artifacts/research/perception_ceiling_100.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Unconditional pose substitution changes the perception–motor interface even on visible objects; it is not a validated performance ceiling. The unrelated untracked implementation was excluded and not opened; exact executed-code identity remains unverified.

### MUG-F32 — Historical mug ACT final-f32-audit

Does this retained mug-only learned-controller revision achieve physically scored placement?

- Population/design: 10 mug-only evaluation seeds 40000–40009. Status: historical development/held-out mug-only evaluation.
- Endpoints: primary — Independently scored physical mug placement, not full-table success. Secondary — Controller completion; Inference timing; Physical predicates.
- Retained outcome: 2/10 independently successful mug placements.
- Controller/source: `src/mise/learned_controller.py` SHA-256 `a95107712b3746cd9462e3c44eb1f37d4466f194a4c4059bd2ab2e32dd214b81`; retained matching source commit(s) `d467000`, `c5580ad`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Exact historical checkpoint/export hashes in the study manifest. Dataset scope: historical_mug.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/learned_checks/final-f32-audit/results.json](../../artifacts/learned_checks/final-f32-audit/results.json); [artifacts/learned_checks/final-f32-audit/manifest.json](../../artifacts/learned_checks/final-f32-audit/manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Model/controller/scene hashes are retained in the original manifest, but exact repository run HEAD is not recorded. Different development revisions/populations; do not pool or treat as full-task ACT evidence. Full time-series traces and large model/data assets are not all committed.

### MUG-REFINED — Historical mug ACT refined-validation

Does this retained mug-only learned-controller revision achieve physically scored placement?

- Population/design: Five mug-only evaluation seeds 30000–30004. Status: historical development/held-out mug-only evaluation.
- Endpoints: primary — Independently scored physical mug placement, not full-table success. Secondary — Controller completion; Inference timing; Physical predicates.
- Retained outcome: 1/5 independently successful mug placements.
- Controller/source: `src/mise/learned_controller.py` SHA-256 `79687b23c7bbff811f95a632b728badf64f46d8c588664aa7f3dd71fe4d150c7`; retained matching source commit(s) `a66b676`, `5b4eae9`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Exact historical checkpoint/export hashes in the study manifest. Dataset scope: historical_mug.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/learned_checks/refined-validation/results.json](../../artifacts/learned_checks/refined-validation/results.json); [artifacts/learned_checks/refined-validation/manifest.json](../../artifacts/learned_checks/refined-validation/manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Model/controller/scene hashes are retained in the original manifest, but exact repository run HEAD is not recorded. Different development revisions/populations; do not pool or treat as full-task ACT evidence. Full time-series traces and large model/data assets are not all committed.

### MUG-TEMPORAL — Historical mug ACT validation-temporal5

Does this retained mug-only learned-controller revision achieve physically scored placement?

- Population/design: The same five numeric mug-only seeds 30000–30004 under another inference configuration. Status: historical development/held-out mug-only evaluation.
- Endpoints: primary — Independently scored physical mug placement, not full-table success. Secondary — Controller completion; Inference timing; Physical predicates.
- Retained outcome: 0/5 independently successful mug placements.
- Controller/source: `src/mise/learned_controller.py` SHA-256 `79687b23c7bbff811f95a632b728badf64f46d8c588664aa7f3dd71fe4d150c7`; retained matching source commit(s) `a66b676`, `5b4eae9`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Exact historical checkpoint/export hashes in the study manifest. Dataset scope: historical_mug.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/learned_checks/validation-temporal5/results.json](../../artifacts/learned_checks/validation-temporal5/results.json); [artifacts/learned_checks/validation-temporal5/manifest.json](../../artifacts/learned_checks/validation-temporal5/manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Model/controller/scene hashes are retained in the original manifest, but exact repository run HEAD is not recorded. Different development revisions/populations; do not pool or treat as full-task ACT evidence. Full time-series traces and large model/data assets are not all committed.

### MUG-CONTEXT — Historical mug ACT context-heldout-50000

Does this retained mug-only learned-controller revision achieve physically scored placement?

- Population/design: 10 mug-only held-out seeds 50000–50009. Status: historical development/held-out mug-only evaluation.
- Endpoints: primary — Independently scored physical mug placement, not full-table success. Secondary — Controller completion; Inference timing; Physical predicates.
- Retained outcome: 10/10 independently successful mug placements.
- Controller/source: `src/mise/learned_controller.py` SHA-256 `846b4f94ebbde94ccde33a71fa6ef63ee8c11c030770c254e7fa0ef0334a8cb6`; retained matching source commit(s) `de4b1d6`, `200e63d`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Exact historical checkpoint/export hashes in the study manifest. Dataset scope: historical_mug.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/learned_checks/context-heldout-50000/results.json](../../artifacts/learned_checks/context-heldout-50000/results.json); [artifacts/learned_checks/context-heldout-50000/manifest.json](../../artifacts/learned_checks/context-heldout-50000/manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Model/controller/scene hashes are retained in the original manifest, but exact repository run HEAD is not recorded. Different development revisions/populations; do not pool or treat as full-task ACT evidence. Full time-series traces and large model/data assets are not all committed.

### STRESS-FINAL — Historical family stress final-matrix

Where does this historical controller fail across five perturbation families?

- Population/design: 10 seeds 1001–1010 repeated across lighting, background, physical, shape and combined families; 50 condition cases. Status: historical development/held-out stress diagnostic.
- Endpoints: primary — Independent full-task success under each family. Secondary — Family-specific failures; Scene change manifests.
- Retained outcome: 18/50 condition successes across 10 unique seeds.
- Controller/source: `src/mise/full_task.py` SHA-256 `32b79df50b64f84af3b30ee692fe16cf2c7665a015a1bf6507f9541d93127754`; retained matching source commit(s) `a66b676`, `5b4eae9`. `src/mise/learned_controller.py` SHA-256 `a95107712b3746cd9462e3c44eb1f37d4466f194a4c4059bd2ab2e32dd214b81`; retained matching source commit(s) `d467000`, `c5580ad`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Deterministic controller revision plus any historical learned-mug configuration specified in the manifest; not corrected VLA checkpoints. Dataset scope: historical_family_stress.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/robustness/final-matrix/results.json](../../artifacts/robustness/final-matrix/results.json); [artifacts/robustness/final-matrix/manifest.json](../../artifacts/robustness/final-matrix/manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Five repeated families per seed are not independent environment draws. Different source revisions across stages prevent interpreting totals as one controlled improvement experiment. Numeric seeds 6001–6002/7001–7010 recur in later intervention studies; different controller/conditions, not identical episodes. Exact source/scene hashes exist, but retained scenes/source snapshots are incomplete in the numerical archive.

### STRESS-VISION — Historical family stress perception-fix-matrix

Where does this historical controller fail across five perturbation families?

- Population/design: The same 10 seeds 1001–1010 and five families as STRESS-FINAL, but an altered historical implementation; 50 cases. Status: historical development/held-out stress diagnostic.
- Endpoints: primary — Independent full-task success under each family. Secondary — Family-specific failures; Scene change manifests.
- Retained outcome: 24/50 condition successes across 10 unique seeds.
- Controller/source: `scripts/evaluate_full_task.py` SHA-256 `daaff764373066aa7dc33fa26cb7e0f8b1e27285cab8fd0c556a18b8fd410e0c`; retained matching source commit(s) `a66b676`, `5b4eae9`. `src/mise/full_task.py` SHA-256 `32b79df50b64f84af3b30ee692fe16cf2c7665a015a1bf6507f9541d93127754`; retained matching source commit(s) `a66b676`, `5b4eae9`. `src/mise/learned_controller.py` SHA-256 `79687b23c7bbff811f95a632b728badf64f46d8c588664aa7f3dd71fe4d150c7`; retained matching source commit(s) `a66b676`, `5b4eae9`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Deterministic controller revision plus any historical learned-mug configuration specified in the manifest; not corrected VLA checkpoints. Dataset scope: historical_family_stress.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/robustness/perception-fix-matrix/results.json](../../artifacts/robustness/perception-fix-matrix/results.json); [artifacts/robustness/perception-fix-matrix/manifest.json](../../artifacts/robustness/perception-fix-matrix/manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Five repeated families per seed are not independent environment draws. Different source revisions across stages prevent interpreting totals as one controlled improvement experiment. Numeric seeds 6001–6002/7001–7010 recur in later intervention studies; different controller/conditions, not identical episodes. Exact source/scene hashes exist, but retained scenes/source snapshots are incomplete in the numerical archive.

### STRESS-PILOT — Historical family stress accepted-heldout-pilot

Where does this historical controller fail across five perturbation families?

- Population/design: Two seeds 6001–6002 repeated across five families; 10 cases. Status: historical development/held-out stress diagnostic.
- Endpoints: primary — Independent full-task success under each family. Secondary — Family-specific failures; Scene change manifests.
- Retained outcome: 5/10 condition successes across 2 unique seeds.
- Controller/source: `scripts/evaluate_full_task.py` SHA-256 `daaff764373066aa7dc33fa26cb7e0f8b1e27285cab8fd0c556a18b8fd410e0c`; retained matching source commit(s) `a66b676`, `5b4eae9`. `src/mise/full_task.py` SHA-256 `32b79df50b64f84af3b30ee692fe16cf2c7665a015a1bf6507f9541d93127754`; retained matching source commit(s) `a66b676`, `5b4eae9`. `src/mise/learned_controller.py` SHA-256 `79687b23c7bbff811f95a632b728badf64f46d8c588664aa7f3dd71fe4d150c7`; retained matching source commit(s) `a66b676`, `5b4eae9`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Deterministic controller revision plus any historical learned-mug configuration specified in the manifest; not corrected VLA checkpoints. Dataset scope: historical_family_stress.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/robustness/accepted-heldout-pilot/results.json](../../artifacts/robustness/accepted-heldout-pilot/results.json); [artifacts/robustness/accepted-heldout-pilot/manifest.json](../../artifacts/robustness/accepted-heldout-pilot/manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Five repeated families per seed are not independent environment draws. Different source revisions across stages prevent interpreting totals as one controlled improvement experiment. Numeric seeds 6001–6002/7001–7010 recur in later intervention studies; different controller/conditions, not identical episodes. Exact source/scene hashes exist, but retained scenes/source snapshots are incomplete in the numerical archive.

### STRESS-7000 — Historical family stress context-fork-final-7000

Where does this historical controller fail across five perturbation families?

- Population/design: 10 seeds 7001–7010 repeated across five families; 50 cases under a different historical controller from DWELL-CONF. Status: historical development/held-out stress diagnostic.
- Endpoints: primary — Independent full-task success under each family. Secondary — Family-specific failures; Scene change manifests.
- Retained outcome: 29/50 condition successes across 10 unique seeds.
- Controller/source: `scripts/evaluate_full_task.py` SHA-256 `daaff764373066aa7dc33fa26cb7e0f8b1e27285cab8fd0c556a18b8fd410e0c`; retained matching source commit(s) `a66b676`, `5b4eae9`. `src/mise/full_task.py` SHA-256 `dba9e84851b82d8bf203dfdfbede6a97579610b02f780c150faac639829ecabb`; retained matching source commit(s) `de4b1d6`, `200e63d`. `src/mise/learned_controller.py` SHA-256 `846b4f94ebbde94ccde33a71fa6ef63ee8c11c030770c254e7fa0ef0334a8cb6`; retained matching source commit(s) `de4b1d6`, `200e63d`. Matching source blobs do not establish the whole-repository run HEAD.
- Model/dataset: Deterministic controller revision plus any historical learned-mug configuration specified in the manifest; not corrected VLA checkpoints. Dataset scope: historical_family_stress.
- Execution HEAD: **Unknown / not explicitly recorded**; do not substitute archive or source-history commits. First retained primary-result archive: `d9b0291` (2026-09-29 23:21:25 UTC).
- Protocol freeze: No prospective study-specific freeze established. Seed/config files may have been added after outcomes or used for development.
- Raw results/manifests: [artifacts/robustness/context-fork-final-7000/results.json](../../artifacts/robustness/context-fork-final-7000/results.json); [artifacts/robustness/context-fork-final-7000/manifest.json](../../artifacts/robustness/context-fork-final-7000/manifest.json)
- Analysis/interpretation: [docs/research/paper-evidence-archive.md](../../docs/research/paper-evidence-archive.md)
- Retained implementation context: No dedicated frozen file identified.
- Limits: Five repeated families per seed are not independent environment draws. Different source revisions across stages prevent interpreting totals as one controlled improvement experiment. Numeric seeds 6001–6002/7001–7010 recur in later intervention studies; different controller/conditions, not identical episodes. Exact source/scene hashes exist, but retained scenes/source snapshots are incomplete in the numerical archive.

## Existing runtime context for planning only

These are sums of already saved wall-time fields, not new benchmark runs, guaranteed budgets or matched speed claims. There is no meaningful grand total: repeated populations, a separately saved adaptive baseline and different logging scopes overlap. Absent timing fields are unknown, not zero.

| Existing workload | Recorded wall seconds | Scope and caution |
| --- | ---: | --- |
| REC-100 adaptive, 100 episodes | 1,147.290994 | About 11.473 s/episode; useful order-of-magnitude proxy for analogous deterministic-control studies, not a guarantee |
| READY-DEV / READY-CONF, 100 each | 1,146.021612 / 1,134.680403 | Diagnostic collection paths; different seed populations |
| DWELL-CONF, 300 episodes | 3,169.549020 | Baseline 1,063.312723; always 1,063.339334; gated 1,042.896963; differing failures preclude interpreting sums as policy speed benefit |
| VLA-CL50, 350 episodes | 4,508.505103 | About 75.14 min summed episode time; includes seven arms; ungated subtotal 573.979119 s |
| VLA-CONTRAST, 120 episodes | 1,383.571123 | About 23.06 min summed episode time; raw start-to-completion 23.13 min includes additional orchestration scope |
| Fresh source collection, 25 attempts | 22,853.866978 | About 6.35 h with three-camera recording; not a proxy for ordinary online evaluation |
| Corrected five-model training | 1,173.866991 | Same fixed dataset; summed H100 MIG training timing, not five new environment populations |
| Fresh five-model normal + modality evaluation | 149.499989 | Saved evaluation timing only, not source collection or training |
| Offline OOD new inference + image preparation | 284.232549 + 337.256723 | Same frozen source trajectories; excludes unrelated prior clean inference |

Contrast arm totals are ungated **347.394131 s**, clean **409.766259 s**, moderate **411.115931 s**, strong **215.294802 s**. Strong stops early: less completed work is not better throughput. Saved timing fields and exact selectors are retained in each study's `existing_runtime_records`; training provenance contains its separate runtime scope.

## Interpretation constraints carried into revision planning

- Registered recovery availability/use is supported in REC-100; REG-100 changes whole registries, including candidate availability. Neither isolates state-aware ranking. Under the inspected default memory-free costs, direct-first order is fixed; do not promote registry comparisons into learned/dynamic ranking evidence.
- Physical certification is an independent offline score, not online privileged feedback. VLA labels are controller phase/command rules, not physical-success labels; the gate is task-specific and veto-only.
- Clean matching supports inspectability and structural consistency, not improved success, equivalence or general safety. Contrast demonstrates an unnecessary task-specific veto for one checkpoint; its sequence `1,1,2,2` is lagging relative to the eligible state, not temporally decreasing predictions.
- Development positives, failed confirmations, negative diagnostic controls, selected failure cases, deficient learned comparators and legacy throughput all remain in the index. They are not interchangeable evidence tiers.
- For future inference, pair on environment seed and account for shared source trajectories/fitted models. Retained Wilson intervals or exact paired tests do not by themselves solve dependence, selection or multiplicity.
- Reviewer R2 is addressed by this index; R3's access and remaining provenance limits are assessed in the [response memo](independent-review-revision-plan.md). The inventory does not fabricate historical AUC, certify unrecorded ACT checkpoint bindings, or convert draft protocols into executed studies.
