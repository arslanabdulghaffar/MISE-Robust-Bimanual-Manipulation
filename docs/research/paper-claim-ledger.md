# Paper claim ledger — Phase 6

Evidence cutoff: `c8e921ab56bce3022381b2120b9363cb25359407` (research-paper; private research/main verified equal before synthesis). This is a documentation-only audit, not a new experiment. The [evidence matrix](paper-evidence-matrix.md) supplies exact quantities and sources; the [statistical audit](paper-statistical-audit.md) governs denominators and abstract eligibility.

## Classification rules

**SUPPORTED** means the stated, bounded claim follows from retained evidence; it is not a claim of novelty or universal validity. **SUPPORTED WITH QUALIFICATION** requires the stated restriction every time the claim is used. **NOT SUPPORTED** must not appear as an achieved contribution. Local-only evidence is distinguishable from a committed result: documenting its checksum does not archive the underlying data.

## SUPPORTED

| ID | Allowed claim | Evidence and non-negotiable scope |
| --- | --- | --- |
| S1 | MISE integrates a task-specific learned RGB-and-language progress/skill gate with constrained execution. | I–N; seven-class ResNet18/text-fusion classifier. It authorizes a registered skill; it does not generate joint trajectories or the DAG. |
| S2 | Full-task physical execution is deterministic and camera-guided. | `src/mise/full_task.py`, `full_vision.py`, `planner.py`; calibrated fiducials, joint/action history, registered seven-node table task, two simulated SO-101 arms. |
| S3 | The task graph validates dependencies and a registered drawer/mug parallel group. | Graph validation and controller signatures; parallel nodes 1 and 7, handoff reserves both arms. This is not arbitrary collision-free parallel scheduling. |
| S4 | Online camera verification and bounded candidate selection implement adaptive recovery. | A–B and recovery supervisor source. Registered correction motions, feasibility/cost ranking, bounded attempts; selection is adaptive, motions are predefined. |
| S5 | Independent physical scoring can reject apparent or symbolic completion. | F, M–N: handoff certification fails despite final placements and all symbolic steps completing. Privileged evaluator state is not a policy input. |
| S6 | Corrected training is stable across five model seeds on the fixed test set. | J: all five score 100% on the same four represented, previously inspected trajectories; this is retraining sensitivity, not fresh generalization. |
| S7 | The frozen gate retains high but imperfect fresh-trajectory performance. | K: 97.333% mean record accuracy, model SD 0.013 pp, 24 represented successful trajectories; none perfectly classified. |
| S8 | The learned gate is compatible with clean matched closed-loop execution in the tested envelope. | M: all five models and both controls succeed on the same 47/50 environments, no gate rejections; zero discordance is not equivalence. |
| S9 | Strong gate-input contrast degradation exposes a system-level robustness boundary. | N: model 2026, 30 matched environments, factor 0.25; 30 gate stops and 29 additional failures relative to clean, with expected 4 / predicted 2 / latest 3. |
| S10 | The frozen readiness signal predicts handoff outcome imperfectly; an outcome-improving intervention was not confirmed. | G–H: separate signal confirmation and failed primary dwell confirmation. Detection quality and intervention efficacy are different endpoints. |

## SUPPORTED WITH QUALIFICATION

| Term or claim | Required wording/restriction | Unacceptable expansion |
| --- | --- | --- |
| Matched adaptive-recovery benefit | A: local saved 100-seed comparison is 15/100 without recovery or with blind retry versus 96/100 adaptive; explicitly local-only pending archival. Rechecked paired result, not a newly preregistered analysis. | Treating it as an already committed, externally reproducible randomized benchmark; pooling with historical 10-seed runs. |
| Recovery candidate benefit | B: adaptive 96, cautious-only 93, direct-only 86 per 100 matched scenes. Adaptive versus direct-only p = 0.001953125; versus cautious-only p = 0.25; direct versus cautious p = 0.0390625 is exploratory and unadjusted. Registry restrictions also remove the default fork candidate. | Claiming superiority over every candidate, isolating the ranking rule's effect, or an optimized learned recovery policy. |
| Robustness | Name the exact physical or image perturbation, severity, task, endpoint, model population and seed count. C, L and N show substantial failures. | “Robust to visual changes” without the strong-contrast failure; treating a gate-only corruption as controller-perception robustness. |
| Generalization | K: fresh nominal trajectories within the same task/scene family, conditioned on successful source collection; L: fixed offline shifts; N: one model under contrast. | New tasks, arbitrary scenes/language, or real-world generalization. |
| Multimodal reasoning | Use “task-specific multimodal progress classification/authorization.” Intervention tests show sensitivity to both inputs within the bounded corpus. The text encoder mean-pools tokens. | Deliberative reasoning, compositional language competence, general-purpose VLM planning. |
| Adaptive recovery | A–H: deterministic candidate selection and bounded correction primitives. Phase 4/5 used no persistent recovery memory. | Online learned skill acquisition, learned motor recovery, or evidence that persistent memory caused the measured benefit. |
| Closed-loop VLA integration | M–N: gate calls at six step-preparation boundaries, not continuous motor control or continuous recovery gating. Four of six clean authorizations use the completed-phase-plus-DAG route. | Six-of-six exact next-skill classification or VLA-generated plans/actions. |
| Readiness | G: frozen proprioceptive threshold evaluated against privileged offline labels; limited specificity/sensitivity sample sizes. | Guaranteed secure grasp, contact sensing by the model, or proven causal control benefit. |
| Dwell efficiency | H: 33 rather than 93 inserted one-second holds in confirmation; primary efficacy improvement was not confirmed and two baseline handoff successes were lost. | Equivalent efficacy with 64.5% lower latency; total episode time mixes divergent recovery/failure paths. |
| Intel/OpenVINO deployment | O: measured historical model inference on Core Ultra 7 155H CPU, Arc iGPU and AI Boost NPU; preprocessed batch-1 component timing. | Corrected five-model hardware validation, whole-system throughput, real-robot validation, or clean held-out accuracy from the contaminated prototype. |
| Learned motor policy | P: an earlier nominal mug-only action-context policy has a committed 10/10 summary; full-table ACT candidates failed a local smoke seed. Keep these distinct. | Neither “all learned control failed” nor “learned full-task control succeeded.” |
| Verification/safety | Independent physical predicates, fail-closed authorization and retained collision/failure records in simulation. | Formal safety proof or physical hardware safety certification. |

## NOT SUPPORTED

| Prohibited achieved claim | Reason |
| --- | --- |
| End-to-end learned manipulation / learned full-table low-level motor control | Successful full-task studies use deterministic physical skills. Full-table ACT smoke attempts failed. |
| General-purpose VLM planner or learned DAG generation | Bounded rule-based parser constructs the registered plan; the classifier estimates phase/authorization. |
| Arbitrary language understanding | Fixed vocabulary, mean-pooled embeddings, restricted parser and observed paraphrase failures. |
| Broad real-world generalization or real-robot validation | All manipulation trials use MuJoCo; real Intel compute is not a real manipulation robot. |
| Five-model closed-loop OOD validation in Phase 5 | Phase 5 uses training seed 2026 only. Five-model OOD evidence is offline Phase 3B. |
| Equivalence/noninferiority of VLA versus ungated, or gated versus always dwell | No prespecified margin/design; nonsignificant tests and identical outcomes do not establish these claims. |
| VLA improves clean full-task success or is necessary for this canonical task | Ungated, structural control and all learned variants have identical clean outcomes and action/state hashes. |
| Proven real-time end-to-end system or 993 robot tasks/s | Historical iGPU throughput is repeated component inference, excluding images, preprocessing, physics and robot execution. |
| Dwell reliably fixes physical handoff | Primary confirmation p = 0.1796875, with both rescues and losses. |
| The old 100% prototype accuracy is a clean final holdout result | Global class-count loss weighting consumed validation/test labels; superseded by corrected training and fresh holdout. |
| Strong contrast caused 30 additional task failures | It caused 30 gate stops but only 29 additional failures; clean already failed seed 9111. |
| A single handoff mechanism explains every historical and Phase-4/5 failure | Earlier segment traces support specific failure mechanisms; later endpoint-only records cannot identify the same dynamics. |
| Full-table ACT is conclusively inferior to state-of-the-art learned policies | Two local development attempts on the same seed are not a matched, adequately evaluated modern baseline. |

## Writing contract

Every headline number must name its experimental unit and source. Say “observed no degradation” instead of “preserved quality” when equivalence was not tested. Describe improvements from reused/development scenes as exploratory. Use the [reviewer-risk audit](paper-reviewer-risk-audit.md) rather than hiding failed confirmation or baseline limitations. Related-work novelty and journal fit still require a separate literature review; this package contains no new literature claims.
