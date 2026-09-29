# Focused literature review matrix for MISE

Review date: 2026-09-29. MISE evidence baseline: `0b12af567f6823d43ecd19883000e1a17832ea54`. This is a manuscript-foundation review, not an experiment, a systematic-review claim, or a head-to-head benchmark. Companion: [paper positioning and section outlines](paper-positioning.md); internal authority: [evidence matrix](paper-evidence-matrix.md), [claim ledger](paper-claim-ledger.md), and [archive](paper-evidence-archive.md).

## Review protocol and interpretation

- Select papers that constrain a plausible MISE novelty claim, supply a close architectural comparator, or establish evaluation/deployment context. Cover seminal work and a focused 2025–2026 update through the review date.
- Search by named methods and topic combinations: vision-language robotic manipulation; bimanual action chunking; skill grounding and task/motion constraints; visual execution monitoring and failure recovery; VLA robustness; simulated policy evaluation; efficient VLA and OpenVINO benchmarking. Follow primary references to proceedings, author project pages, and arXiv full texts.
- Verify bibliographic identity against the primary publication record. Prefer published proceedings when available; distinguish conference year from proceedings year and label preprints explicitly. Search snippets alone are not used for substantive paper comparisons.
- Read the method/evaluation passages needed for each record; retain source links and section/table anchors. Some publisher PDF/browser fetches failed; primary PDFs were also read in memory using a text extractor. No third-party summary is the basis of a technical claim. No papers or external code were executed.
- Every research-paper record includes citation, contribution, task/domain, learned component, execution/control, recovery/verification, evaluation scope, and an exact MISE difference. “Not reported” is limited to the cited material; it is not a claim that the authors never implemented a capability. “Verification” can mean empirical checks; do not silently equate it to formal assurance.
- The **MISE difference is our comparative inference**, grounded in the cited paper and MISE's retained implementation/evidence. It does not assert a priority claim. Do not rank unmatched success rates, latencies, embodiments, or task populations.
- MISE's term “VLA” denotes a task-specific seven-class RGB/text progress gate here, not a foundation VLM or learned motor policy. Its fixed graph is rule-generated; motor execution and registered recovery are deterministic. Gate rejection is a stop, not demonstrated recovery or guaranteed safety.

## Coverage map

| Requested topic | Records | Main comparison question |
| --- | --- | --- |
| Vision-language / VLA manipulation | V01–V05, E01 | Does learning output low-level actions, subgoals, or only authorize a fixed transition? |
| Bimanual manipulation | V06–V09 | Are coordination and motor trajectories learned or registered deterministic skills? |
| Hierarchical planning / constrained execution | H01–H04, H07–H09 | Does the method search/generate plans or validate and execute a bounded graph? |
| Verification / failure recovery | H02, H05–H06, H09–H10, V10 | What is observed, when is failure detected, and what corrective action is actually evaluated? |
| Learned-system robustness | V05, V09–V10, H06, H10, S01–S03 | Which perturbations, domains, and experimental units support the claim? |
| Hybrid learned + deterministic architectures | H01–H09 | Which interfaces are already established, and what narrower evidence can MISE add? |
| Simulation evaluation | S01–S03, V09 | Is evaluation broad across tasks or validated against real robots? |
| Edge / OpenVINO deployment | E01, D01 | Is timing inference-only, control-stack timing, or actual task throughput? |

## Simulation-based evaluation

### S01 — SIMPLER

**Citation:** Xuanlin Li et al., *Evaluating Real-World Robot Manipulation Policies in Simulation*. CoRL 2024; PMLR 270:3705–3728, 2025. [Publication record](https://proceedings.mlr.press/v270/li25c.html), [proceedings PDF](https://raw.githubusercontent.com/mlresearch/v270/main/assets/li25c/li25c.pdf).

| Field | Record |
| --- | --- |
| Contribution | Evaluation environments with visual/control alignment; tests whether simulated policy rankings track real outcomes. |
| Task/domain | Manipulation on Google Robot and WidowX setups. |
| Learned component | Evaluated pretrained robot policies, including RT-series and Octo; the contribution is evaluation infrastructure. |
| Execution/control | Policy actions executed through simulator controllers calibrated against real trajectories. |
| Recovery/verification | Task-success scoring and sim/real correlation; no new general recovery supervisor is the paper's contribution. |
| Evaluation scope | Over 1,500 paired sim/real evaluations, two embodiments, eight task families; distribution-shift and alignment analyses. |
| Exact difference from MISE | MISE audits one simulated bimanual task without paired real-world validation. SIMPLER's external-validity evidence cannot be inherited by citing it. |

**Evidence anchors:** final PDF §§3–6, including control/visual alignment and paired evaluation; author HTML draft uses Roman-numbered sections. Use the published abstract for the final evaluation scope.

### S02 — LIBERO

**Citation:** Bo Liu, Yifeng Zhu, Chongkai Gao, Yihao Feng, Qiang Liu, Yuke Zhu, and Peter Stone, *LIBERO: Benchmarking Knowledge Transfer for Lifelong Robot Learning*. NeurIPS 2023, Datasets and Benchmarks. [Publication record](https://proceedings.neurips.cc/paper_files/paper/2023/hash/8c3c666820ea055a77726d66fc7d447f-Abstract-Datasets_and_Benchmarks.html), [final PDF](https://proceedings.neurips.cc/paper_files/paper/2023/file/8c3c666820ea055a77726d66fc7d447f-Paper-Datasets_and_Benchmarks.pdf).

| Field | Record |
| --- | --- |
| Contribution | Procedural task construction and benchmark for declarative/procedural knowledge transfer and forgetting. |
| Task/domain | Language-conditioned simulated manipulation built on robosuite. |
| Learned component | Behavioral-cloning visuolinguistic policies; recurrent/transformer architectures and lifelong-learning algorithms. |
| Execution/control | Policies output continuous end-effector actions, not MISE-style skill authorization. |
| Recovery/verification | Conjunctive goal predicates score completion; a dedicated online recovery supervisor is not its focus. |
| Evaluation scope | Four original suites, 130 tasks, human demonstrations; architecture, task-order and pretraining studies. LIBERO-100 is split into 90/10 subsets. |
| Exact difference from MISE | LIBERO studies transfer across tasks; MISE freezes one task and studies matched gate/control boundaries. Its 24 fresh trajectories are not 24 tasks. |

**Evidence anchors:** final PDF §§2, 4–5, Appendix E.2 (loss versus success). Cite the published title above, not the different early arXiv title. Do not confuse the original four-suite taxonomy with later five-directory dataset packaging.

### S03 — VLABench

**Citation:** Shiduo Zhang, Zhe Xu, Peiju Liu, Xiaopeng Yu, Yuan Li, Qinghui Gao, Zhaoye Fei, Zhangyue Yin, Zuxuan Wu, Yu-Gang Jiang, and Xipeng Qiu, *VLABench: A Large-Scale Benchmark for Language-Conditioned Robotics Manipulation with Long-Horizon Reasoning Tasks*. ICCV 2025, pp. 11142–11152. [Publication record](https://openaccess.thecvf.com/content/ICCV2025/html/Zhang_VLABench_A_Large-Scale_Benchmark_for_Language-Conditioned_Robotics_Manipulation_with_Long-Horizon_ICCV_2025_paper.html), [final PDF](https://openaccess.thecvf.com/content/ICCV2025/papers/Zhang_VLABench_A_Large-Scale_Benchmark_for_Language-Conditioned_Robotics_Manipulation_with_Long-Horizon_ICCV_2025_paper.pdf).

| Field | Record |
| --- | --- |
| Contribution | Benchmark for implicit instructions, knowledge transfer, and long-horizon manipulation reasoning. |
| Task/domain | Simulated manipulation: 60 primitive and 40 composite task categories; over 2,000 objects. |
| Learned component | Evaluated VLA policies, VLMs, and modular foundation-model workflows. |
| Execution/control | Both learned actions and skill-library/DSL workflows; automated demonstrations use heuristic skills and planning. |
| Recovery/verification | Success, intention and progress metrics; operation-sequence/DAG comparison for VLM evaluation. Not a new certified recovery controller. |
| Evaluation scope | Visual, linguistic, knowledge and task-generalization tracks across distinct model/workflow families. |
| Exact difference from MISE | Broader language/tasks and explicit sequence evaluation already exist. MISE instead traces a fixed graph's progress authorizations against independent physical outcomes and isolated gate-input corruption. |

**Evidence anchors:** final PDF §§3–4 and Figure 3; [author full-text draft](https://arxiv.org/html/2412.18194v1) §§3–4, 8–10 for implementation details. Final and draft subsection numbering differ; do not transfer draft benchmark scores into a purported final-results comparison.

## Efficient learned control and deployment context

### E01 — SmolVLA

**Citation:** Mustafa Shukor et al., *SmolVLA: A Vision-Language-Action Model for Affordable and Efficient Robotics*. arXiv:2506.01844, 2025, preprint. [Primary record](https://arxiv.org/abs/2506.01844), [full text v1](https://arxiv.org/html/2506.01844v1).

| Field | Record |
| --- | --- |
| Contribution | Compact VLA and asynchronous observation/action-chunk execution for affordable robotics. |
| Task/domain | Simulated manipulation and real SO-100/SO-101 pick/place, stacking and sorting. |
| Learned component | Pretrained compact VLM coupled to a flow-matching action expert; community robot demonstrations. |
| Execution/control | Generates continuous action chunks; asynchronous client/server stack overlaps prediction and execution. |
| Recovery/verification | Repeated observations and action updates; an explicit constraint-verified recovery supervisor is not established by the cited evaluation. |
| Evaluation scope | LIBERO and Meta-World, four real-world datasets; architecture and asynchronous-execution ablations. Real-world scoring includes partial subtasks. |
| Exact difference from MISE | SmolVLA learns motor actions and tests real robots. MISE learns only progress authorization; its legacy OpenVINO classifier timing is not a comparable motor-policy throughput measurement. |

**Evidence anchors:** §§3.1–3.3, 4.1–4.6, 5.1. Do not label the paper's partial real-task scores as binary full-task success. No OpenVINO deployment claim is inferred from this paper.

### D01 — OpenVINO technical documentation (not a research paper)

**Citation:** Intel/OpenVINO, *Benchmark Tool* and *High-level Performance Hints*, versioned 2024 documentation, accessed 2026-09-29. [Benchmark documentation](https://docs.openvino.ai/2024/learn-openvino/openvino-samples/benchmark-tool.html), [performance-hint documentation](https://docs.openvino.ai/2024/openvino-workflow/running-inference/optimize-inference/high-level-performance-hints.html). This is vendor-maintained primary technical guidance, not peer-reviewed robotics evidence.

| Field | Record |
| --- | --- |
| Contribution | Defines runtime benchmarking configuration and latency/throughput-oriented inference modes. |
| Task/domain | Neural-network deployment, not robot task execution. |
| Learned component | User-supplied model; the toolkit does not supply a MISE policy. |
| Execution/control | Compiled inference with device, batch, request and stream settings; no robot controller. |
| Recovery/verification | Runtime measurements are not physical outcome checks or safety guarantees. |
| Evaluation scope | Tool guidance and examples, not an independently replicated robotics study. Inference-only timing can omit input setup. |
| Exact difference from MISE | Clarifies how to describe its historical prepared-input CPU/iGPU/NPU timings. Neither documentation nor fast classifier calls establish corrected-checkpoint validation, end-to-end deadlines, or robot tasks per second. |

**Evidence anchors:** Benchmark Tool “Configuration Options,” “Advanced Usage” (`-inference_only`), and example output; performance-hint latency/throughput section. Versioned documentation is methodological context, not a claim about the exact software version used by MISE; use its committed benchmark/environment record for that.

## VLA, bimanual manipulation, and robustness

### V01 — RT-1

Citation: Anthony Brohan, Noah Brown, Justice Carbajal, et al. *RT-1: Robotics Transformer for Real-World Control at Scale*. Robotics: Science and Systems (RSS), 2023; preprint first posted 2022. [Official proceedings and authors](https://roboticsproceedings.org/rss19/p025.html); DOI [10.15607/RSS.2023.XIX.025](https://doi.org/10.15607/RSS.2023.XIX.025); [arXiv:2212.06817v2](https://arxiv.org/html/2212.06817v2).

- Contribution: Scalable language-conditioned robot control trained on roughly 130,000 demonstrations from 13 robots.
- Task/domain: Real mobile-manipulator tasks with varied natural-language instructions.
- Learned component: A transformer maps image history and instruction embeddings to discretized arm, gripper, base, and termination commands.
- Execution/control: Repeated policy inference supplies feedback control; an external high-level planner composes longer sequences.
- Recovery/verification: Reactive observations and learned termination are present. A separately budgeted recovery registry or independent contact certificate is not reported in the inspected core method.
- Evaluation scope: Trained/new instructions, distractors, backgrounds, and longer task sequences on real robots.
- Exact difference from MISE: Learned low-level behavior across many instructions versus a narrow learned authorization signal with controller-supplied physical skills. MISE cannot claim greater generalization from classifier accuracy.

Evidence anchor: §§3–6 of the [paper](https://arxiv.org/html/2212.06817v2).

### V02 — RT-2

Citation: Brianna Zitkovich et al. *RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control*. CoRL 2023, PMLR 229:2165–2183. [Official proceedings/citation](https://proceedings.mlr.press/v229/zitkovich23a.html); [arXiv:2307.15818](https://arxiv.org/abs/2307.15818). Use the published author order: the arXiv record starts with Anthony Brohan, whereas the proceedings citation starts with Brianna Zitkovich.

- Contribution: Transfers web-trained vision-language representations into robot action prediction through co-fine-tuning.
- Task/domain: Real-robot manipulation, including novel objects and semantically specified goals.
- Learned component: A pretrained vision-language model emits action tokens encoding end-effector displacement, gripper state, and termination.
- Execution/control: Repeated inference directly controls the robot; large-model deployment uses remote accelerators.
- Recovery/verification: A distinct bounded physical-recovery supervisor or independent contact certifier is not reported. Semantic transfer does not automatically add physical skills absent from robot training.
- Evaluation scope: More than 6,000 real-robot trials spanning objects, environments, and semantic tasks.
- Exact difference from MISE: Foundation-model motor-action prediction versus a small, task-specific progress classifier that retains controller authority. Their outputs, data, and success denominators are not interchangeable.

Evidence anchor: §§3–5 of the [full text](https://arxiv.org/html/2307.15818).

### V03 — OpenVLA

Citation: Moo Jin Kim, Karl Pertsch, Siddharth Karamcheti, et al. *OpenVLA: An Open-Source Vision-Language-Action Model*. CoRL 2024; proceedings published 2025, PMLR 270:2679–2713. [Official proceedings/citation](https://proceedings.mlr.press/v270/kim25c.html); [arXiv:2406.09246v3](https://arxiv.org/html/2406.09246v3); [author project](https://openvla.github.io/).

- Contribution: Open seven-billion-parameter robot policy trained on approximately 970,000 trajectories, with resource-efficient adaptation.
- Task/domain: Multi-task real-robot manipulation on several single-arm platforms.
- Learned component: Pretrained visual features and a language model map a camera image/instruction to discretized end-effector/gripper actions.
- Execution/control: Direct feedback control; the deployment analysis distinguishes offline token accuracy from timing-dependent closed-loop performance.
- Recovery/verification: An explicit independent physical certificate or bounded recovery registry is not reported.
- Evaluation scope: WidowX/Google Robot tasks and Franka fine-tuning. The original paper identifies single-image input and high-frequency bimanual control as limitations/future work, not limitations of every later derivative.
- Exact difference from MISE: An adaptable pretrained motor policy versus a fixed-task gate/controller decomposition; their offline and physical endpoints cannot be equated.

Evidence anchor: §§3, 5–6 of the [paper](https://arxiv.org/html/2406.09246v3).

### V04 — π0

Citation: Kevin Black, Noah Brown, Danny Driess, et al. *π0: A Vision-Language-Action Flow Model for General Robot Control*. RSS 2025; initial preprint 2024. [Official proceedings](https://www.roboticsproceedings.org/rss21/p010.html); DOI [10.15607/RSS.2025.XXI.010](https://doi.org/10.15607/RSS.2025.XXI.010); [arXiv:2410.24164](https://arxiv.org/abs/2410.24164). The inspected [full text is v4, dated January 2026](https://arxiv.org/html/2410.24164v4), not a new paper first published in 2026.

- Contribution: Integrates a flow-matching action expert with a pretrained vision-language model for general robot control.
- Task/domain: Dexterous single-arm, bimanual, and mobile manipulation.
- Learned component: Continuous action chunks conditioned on images, text, and robot state.
- Execution/control: Chunks execute at robot-control rates; longer tasks can receive external high-level language guidance.
- Recovery/verification: Training explicitly includes mistakes and corrections, so “no recovery capability” would be inaccurate. A separately enumerated bounded recovery registry and independent contact certificate are not reported.
- Evaluation scope: Real robots across several configurations, with direct prompts, high-level guidance, and task adaptation.
- Exact difference from MISE: π0 learns the motor policy; MISE's learned component only authorizes fixed graph execution. Hierarchy or long-horizon manipulation alone does not distinguish MISE.

Evidence anchor: §§III–VI of the [reviewed version](https://arxiv.org/html/2410.24164v4).

### V05 — π0.5

Citation: Kevin Black, Noah Brown, James Darpinian, et al. *π0.5: a Vision-Language-Action Model with Open-World Generalization*. CoRL 2025, PMLR 305:17–40. [Official proceedings/citation](https://proceedings.mlr.press/v305/black25a.html); [arXiv:2504.16054v1](https://arxiv.org/html/2504.16054v1).

- Contribution: Combines heterogeneous robot, web, and semantic-subtask data to improve generalization.
- Task/domain: Mobile bimanual household manipulation, including previously unseen homes.
- Learned component: A high-level subtask predictor and low-level action chunks conditioned on its output form a learned hierarchy.
- Execution/control: Joint targets and base velocities use PD tracking, explicitly without additional trajectory planning or collision detection in the described stack.
- Recovery/verification: A separate bounded recovery supervisor and independent contact certificate are not reported; unfamiliar interactions and looping/distracted behavior remain limitations.
- Evaluation scope: New real homes and task-progress rubrics, not only binary success.
- Exact difference from MISE: Learned semantic choice and motor control versus a task-specific gate constrained by a supplied graph/controller. Bounded authority and its diagnostic experiment, not hierarchy itself, are the relevant MISE distinction.

Evidence anchor: §§IV–VI and Appendix A-B of the [paper](https://arxiv.org/html/2504.16054v1).

### V06 — ACT / ALOHA

Citation: Tony Z. Zhao, Vikash Kumar, Sergey Levine, and Chelsea Finn. *Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware*. RSS 2023. [Official proceedings](https://roboticsproceedings.org/rss19/p016.html); DOI [10.15607/RSS.2023.XIX.016](https://doi.org/10.15607/RSS.2023.XIX.016); [arXiv:2304.13705v1](https://arxiv.org/html/2304.13705v1); [author project](https://tonyzhaozh.github.io/aloha/).

- Contribution: Accessible bimanual demonstration hardware and an action-chunking imitation-learning method.
- Task/domain: Fine-grained, dexterous bimanual manipulation.
- Learned component: A conditional variational transformer predicts both arms' joint-target sequences from images and joint positions. Original ACT is not a language-conditioned foundation VLA.
- Execution/control: Low-level controllers track targets; temporal ensembling combines overlapping predictions to reduce discontinuity and compounding errors.
- Recovery/verification: Reactive replanning is present. A distinct symbolic recovery registry and independently certified physical completion are not reported.
- Evaluation scope: Two simulated tasks and six real bimanual tasks.
- Exact difference from MISE: Learned motor trajectories versus hand-authored physical skills plus a learned progress gate. MISE's two local smoke failures do not establish a faithful, adequately evaluated ACT baseline and cannot support an outperformance claim.

Evidence anchor: §§IV–V of the [full text](https://arxiv.org/html/2304.13705v1).

### V07 — Mobile ALOHA

Citation: Zipeng Fu, Tony Z. Zhao, and Chelsea Finn. *Mobile ALOHA: Learning Bimanual Mobile Manipulation using Low-Cost Whole-Body Teleoperation*. CoRL 2024; proceedings published 2025, PMLR 270:4066–4083. [Official proceedings/citation](https://proceedings.mlr.press/v270/fu25b.html); [arXiv:2401.02117v1](https://arxiv.org/html/2401.02117v1); [author project](https://mobile-aloha.github.io/). The arXiv title uses “with,” while the proceedings title uses “using.”

- Contribution: Whole-body bimanual teleoperation and co-training static/mobile demonstrations for imitation learning.
- Task/domain: Real-world mobile bimanual manipulation.
- Learned component: ACT, diffusion-policy, and retrieval-style variants learn coordinated arm/base behavior.
- Execution/control: The action vector joins arm/gripper targets with base velocity; visuomotor feedback guides execution.
- Recovery/verification: A separate recovery registry or independent contact certificate is not reported in the inspected system.
- Evaluation scope: Seven real tasks including the appendix's High Five. Most use 50 demonstrations, with explicit exceptions; that training count is not universal.
- Exact difference from MISE: Learned whole-body mobile manipulation on real hardware versus fixed-base simulated skills plus an authorization gate. Neither low-cost bimanual hardware nor coordinated learned manipulation is MISE novelty.

Evidence anchor: §§3–7 and Appendix A.1 of the [paper](https://arxiv.org/html/2401.02117v1).

### V08 — RDT-1B

Citation: Songming Liu, Lingxuan Wu, Bangguo Li, Hengkai Tan, Huayu Chen, Zhengyi Wang, Ke Xu, Hang Su, and Jun Zhu. *RDT-1B: a Diffusion Foundation Model for Bimanual Manipulation*. ICLR 2025; initial preprint 2024. [Official proceedings PDF](https://proceedings.iclr.cc/paper_files/paper/2025/file/49f80e4d2471ad4f2edf4f5f1ab62339-Paper-Conference.pdf); [arXiv:2410.07864v2](https://arxiv.org/html/2410.07864v2); [author project](https://rdt-robotics.github.io/rdt-robotics/).

- Contribution: A 1.2-billion-parameter diffusion model with shared physical action representations for multi-robot pretraining and bimanual adaptation.
- Task/domain: Language-conditioned dexterous bimanual manipulation, including handover.
- Learned component: Action chunks conditioned on language, images, proprioception, and control frequency; fine-tuning uses over 6,000 bimanual episodes.
- Execution/control: Direct motor-target prediction, rather than selection of fixed symbolic skills.
- Recovery/verification: Stage/task outcomes are evaluated; a separate bounded recovery registry or independent contact-certification interface is not reported.
- Evaluation scope: Real-robot unseen-object, new-room, instruction-following, dexterous-task, and few-demonstration adaptation tests.
- Exact difference from MISE: A broad pretrained/adapted motor policy versus restricted learned gate authority. Bimanual language conditioning or handover alone cannot establish MISE novelty.

Evidence anchor: §§3–5 and evaluation details in the [paper](https://arxiv.org/html/2410.07864v2).

### V09 — RoboTwin 2.0

Citation: Tianxing Chen, Zanxin Chen, Baijun Chen, et al. *RoboTwin 2.0: A Scalable Data Generator and Benchmark with Strong Domain Randomization for Robust Bimanual Robotic Manipulation*. [arXiv:2506.18088v2](https://arxiv.org/html/2506.18088v2), 2025. The [official documentation](https://robotwin-platform.github.io/doc/) and [author repository](https://github.com/robotwin-Platform/RoboTwin) now identify ICML 2026; the documentation still supplies an arXiv-2025 BibTeX entry. Retain that verified preprint identifier until final proceedings metadata is obtained; do not assign the earlier RoboTwin paper's CVPR venue to this version.

- Contribution: Scalable demonstration generation and a domain-randomized bimanual benchmark.
- Task/domain: Fifty simulated manipulation tasks, five embodiments, and real sim-to-real tests.
- Learned component: A language-model code agent, visual observer, and evaluated motor-policy learners.
- Execution/control: Generated programs call skill APIs; downstream learned policies execute manipulation actions.
- Recovery/verification: Execution logs and visual feedback drive bounded code repair during data generation, not automatically runtime policy recovery. A MISE-style independent contact certificate is not established by the inspected description.
- Evaluation scope: Clutter, lighting, backgrounds, table-height and language variation; four real bimanual sim-to-real tasks.
- Exact difference from MISE: Broad data/benchmark generation versus one-task gate/controller compatibility and corruption experiments. Programmatic execution, visual feedback, and bounded repair already occur here; MISE must not claim their first combination.

Evidence anchor: §§2–4 of the [full text](https://arxiv.org/html/2506.18088v2).

### V10 — SO-101 failure/recovery benchmark, 2026

Citation: Yi Yu and Xinchuan Qiu. *Benchmarking Vision-Language-Action Models on SO-101: Failure and Recovery Analysis*. [arXiv:2606.08881v2](https://arxiv.org/html/2606.08881v2), June 2026 preprint. No verified venue/DOI: the inspected paper contains placeholder ACM conference/DOI fields, which must not enter a bibliography as real metadata.

- Contribution: Empirical comparison emphasizing failure and recovery beyond task success.
- Task/domain: Four real SO-101 manipulation tasks; bimanual evaluation is not reported.
- Learned component: Compared ACT, SmolVLA, WallX, and π0.5 policies; no new learned architecture is introduced.
- Execution/control: The compared policies execute learned actions on the robot.
- Recovery/verification: Reports autonomous recovery from failure situations, not a new standalone recovery algorithm. Independent contact certification is not reported.
- Evaluation scope: Twenty trials per policy/task, 320 total. Caution: §2.5.2 specifies one primary failure category, but Tables 4/6 contain overlapping counts; do not reuse category percentages as exclusive proportions.
- Exact difference from MISE: Real low-cost-arm failure characterization versus matched simulated gate-only interventions and separate gate/physical outcomes. Failure/recovery analysis beyond success rate is not itself new.

Evidence anchor: §§2.3–2.5 and Tables 3–6 of the [paper](https://arxiv.org/html/2606.08881v2).

## Hierarchical, hybrid, verification, and recovery methods

### H01 — SayCan

- Citation/source: Michael Ahn et al., *Do As I Can, Not As I Say: Grounding Language in Robotic Affordances*, CoRL 2022; PMLR 205:287–318, published 2023. [Proceedings](https://proceedings.mlr.press/v205/ichter23a.html); [arXiv:2204.01691](https://arxiv.org/abs/2204.01691). The paper's alphabetical author list starts Ahn; the publisher's exported citation instead starts Brian Ichter. Preserve this bibliographic discrepancy when importing metadata.
- Contribution: Combine instruction relevance with state-dependent skill feasibility to select a sequence of executable skills.
- Domain: Real mobile manipulation in kitchen environments.
- Learned component: Pretrained language model, language-conditioned policies, and learned skill value functions.
- Execution/control: Sequentially select and execute skills; policies are trained through imitation or reinforcement learning.
- Verification/recovery: Affordance scores ground selection. Section 8 explicitly discusses difficulty reacting to an executed skill's failure despite a high value estimate.
- Evaluation scope: Planning and execution are distinguished across 101 real-world instructions.
- Exact difference from MISE: SayCan generates skill sequences and uses learned visuomotor execution. MISE's rule-based DAG owns succession; its small learned classifier only authorizes progress, and deterministic recovery is separate.

Evidence anchors: [full text v2](https://arxiv.org/html/2204.01691v2), §§3–4 (selection and skills), §5 (evaluation), §8 (limitations).

### H02 — Inner Monologue

- Citation/source: Wenlong Huang et al., *Inner Monologue: Embodied Reasoning through Planning with Language Models*, CoRL 2022; PMLR 205:1769–1782, published 2023. [Proceedings](https://proceedings.mlr.press/v205/huang23c.html); [arXiv:2207.05608](https://arxiv.org/abs/2207.05608).
- Contribution: Convert execution feedback into language that updates the planner's subsequent decisions.
- Domain: Simulated tabletop manipulation, real tabletop manipulation, and real kitchen mobile manipulation.
- Learned component: Pretrained language model and domain-specific learned perception/skills; the planner is prompted rather than task-finetuned.
- Execution/control: An LLM sequences available skills, then receives feedback before continuing or revising the sequence.
- Verification/recovery: Success detectors, scene descriptions, and human feedback can support retries or replanning. Detector implementations differ by domain, including engineered simulator-state feedback.
- Evaluation scope: Experiments across three domains examine feedback configurations and disturbances; human-provided feedback is an explicit experimental component in applicable settings.
- Exact difference from MISE: Feedback revises a language-generated plan. MISE permits no online language replanning: boundary labels authorize its fixed graph, while privileged evaluation does not feed the controller.

Evidence anchors: [full text v1](https://arxiv.org/html/2207.05608v1), §§3.1–3.3 (feedback interfaces and implementations), §4 (domain-specific evaluations).

### H03 — Code as Policies

- Citation/source: Jacky Liang, Wenlong Huang, Fei Xia, Peng Xu, Karol Hausman, Brian Ichter, Pete Florence, and Andy Zeng, *Code as Policies: Language Model Programs for Embodied Control*. [arXiv:2209.07753](https://arxiv.org/abs/2209.07753), 2022 preprint, inspected revision v4 (May 2023); [author project](https://code-as-policies.github.io/). This record identifies the inspected preprint rather than importing an unverified publisher DOI.
- Contribution: Generate robot policy programs from language, including recursively defined helper functions.
- Domain: Tabletop manipulation, drawing, and mobile-robot tasks.
- Learned component: Code-capable LLMs, with perception models accessible through APIs.
- Execution/control: Generated Python composes perception and control primitives, numerical operations, and feedback loops; the output is executable control logic, not just a symbolic action list.
- Verification/recovery: Reactive programs can respond to observations; this is not itself a formal correctness certificate for generated code.
- Evaluation scope: Quantitative simulated tabletop and code-generation tests; real-robot demonstrations are identified as qualitative in §IV.
- Exact difference from MISE: MISE does not synthesize executable policies or continuously parameterize actions through an LLM. It evaluates a frozen class-based authorization interface around pre-existing deterministic code.

Evidence anchors: [full text v4](https://arxiv.org/html/2209.07753v4), §III-D (policy programs), §IV (quantitative/qualitative distinction), Appendix F (reactive-control examples).

### H04 — VoxPoser

- Citation/source: Wenlong Huang, Chen Wang, Ruohan Zhang, Yunzhu Li, Jiajun Wu, and Li Fei-Fei, *VoxPoser: Composable 3D Value Maps for Robotic Manipulation with Language Models*, CoRL 2023. [Proceedings](https://proceedings.mlr.press/v229/huang23b.html); [arXiv:2307.05973](https://arxiv.org/abs/2307.05973).
- Contribution: Translate language and visual grounding into spatial value maps that specify manipulation objectives and constraints.
- Domain: Real tabletop manipulation and simulated task-generalization studies.
- Learned component: LLM-generated code, visual-language grounding, and optional online dynamics learning for contact-rich cases.
- Execution/control: A motion planner optimizes composed maps in a receding-horizon loop; the implementation replans at 5 Hz using cached generated code and operational-space control.
- Verification/recovery: Observation-driven replanning responds to disturbances; map objectives are not independent physical-success certification.
- Evaluation scope: Five real-robot tasks under static and disturbed conditions, plus simulation experiments. Table setting is already among the evaluated tasks.
- Exact difference from MISE: VoxPoser generates spatial objectives for motion planning; MISE authorizes registered phases and executes predefined camera-guided skills. MISE cannot claim novelty merely from language-guided table setting or closed-loop disturbance response.

Evidence anchors: [full text v2](https://arxiv.org/html/2307.05973v2), §§3.1–3.4 (maps and control), §4 implementation and §§4.1–4.2 (evaluation).

### H05 — REFLECT

- Citation/source: Zeyi Liu, Arpit Bahety, and Shuran Song, *REFLECT: Summarizing Robot Experiences for Failure Explanation and Correction*, CoRL 2023; PMLR 229:3468–3484. [Proceedings](https://proceedings.mlr.press/v229/liu23g.html); [arXiv:2306.15724](https://arxiv.org/abs/2306.15724).
- Contribution: Hierarchically summarize execution histories to localize failures, explain causes, and condition correction planning.
- Domain: AI2THOR household tasks and recorded UR5e toy-kitchen executions.
- Learned component: GPT-4 with visual/audio perception models and sentence-embedding action mapping.
- Execution/control: Correction descriptions are mapped to available executable actions rather than directly generating motor torques.
- Verification/recovery: Progressive queries over sensory, event, and subgoal summaries support retrospective diagnosis and corrected plans.
- Evaluation scope: 100 simulated failure scenarios across ten tasks and 30 teleoperated real-robot failure recordings across eleven tasks. Simulation uses ground-truth object/state detection. Table 1 reports simulated correction success; Table 2 reports real-recording explanation/localization, not autonomous real-robot correction success.
- Exact difference from MISE: MISE performs bounded local correction without LLM failure explanations or history-driven plan generation. Its privileged state is confined to independent scoring, unlike REFLECT's stated simulator perception assumptions.

Evidence anchors: [full text v4](https://arxiv.org/html/2306.15724v4), §§3.1–3.3 (pipeline), §4 (RoboFail collection), §5 and Tables 1–2 (evaluation boundaries).

### H06 — DoReMi

- Citation/source: Yanjiang Guo, Yen-Jen Wang, Lihan Zha, and Jianyu Chen, *DoReMi: Grounding Language Model by Detecting and Recovering from Plan-Execution Misalignment*, IROS 2024; preprint first posted 2023. [arXiv:2307.00329](https://arxiv.org/abs/2307.00329). The inspected v4 identifies IROS 2024; an older ICLR submission is not its publication venue.
- Contribution: Couple language planning with skill-specific constraints whose violations trigger recovery.
- Domain: Simulated arm manipulation and simulated/real humanoid tasks.
- Learned component: LLM planner, VLM constraint detector, learned low-level skills where applicable, and an additionally finetuned detector variant.
- Execution/control: Combine learned and model-based skill controllers; periodically query constraint satisfaction during execution.
- Verification/recovery: A detected violation interrupts the skill and supplies feedback for immediate replanning, not merely end-of-skill checking.
- Evaluation scope: Disturbed pick/place/stack and humanoid tasks; real humanoid food preparation and stacking are explicitly evaluated.
- Exact difference from MISE: DoReMi generates constraints and repairs plans during skill execution. MISE queries a task-specific classifier only at phase boundaries and rejects illegal predictions; its deterministic physical recovery is a separate mechanism.

Evidence anchors: [full text v4](https://arxiv.org/html/2307.00329v4), §III and Algorithm 1 (monitor/replan loop), §§IV-A–IV-B and Tables I–II (simulation, hardware, and detector variants).

### H07 — PRoC3S

- Citation/source: Aidan Curtis, Nishanth Kumar, Jing Cao, Tomás Lozano-Pérez, and Leslie Pack Kaelbling, *Trust the PRoC3S: Solving Long-Horizon Robotics Problems with LLMs and Constraint Satisfaction*, CoRL 2024; PMLR 270:1362–1383, published 2025. [Proceedings](https://proceedings.mlr.press/v270/curtis25a.html); [arXiv:2406.05572](https://arxiv.org/abs/2406.05572).
- Contribution: Formulate language-proposed continuous skill programs as constraint-satisfaction problems.
- Domain: Drawing and tabletop object arrangement/manipulation.
- Learned component: An LLM generates parameterized plan programs, parameter bounds, and sampling code.
- Execution/control: Search over continuous parameters while testing kinematic, collision, and physical constraints in an environment model.
- Verification/recovery: Unsatisfied constraints and their skill locations inform a new LLM proposal. This is feasibility-guided program revision, not MISE's independent post-execution physical score.
- Evaluation scope: Three simulated domains and one real Franka tabletop domain in the inspected v2; relying on the older simulation-only abstract would omit hardware evaluation.
- Exact difference from MISE: PRoC3S generates and solves new continuously parameterized plans. MISE validates a registered DAG and gates its progression; it provides neither comparable general constraint search nor a transferred planning guarantee.

Evidence anchors: [full text v2](https://arxiv.org/html/2406.05572v2), §§3–4 (problem and constraint-guided algorithm), §5 (simulated and real evaluation).

### H08 — PDDLStream

- Citation/source: Caelan Reed Garrett, Tomás Lozano-Pérez, and Leslie Pack Kaelbling, *PDDLStream: Integrating Symbolic Planners and Blackbox Samplers via Optimistic Adaptive Planning*, ICAPS 2020, 30(1):440–448. [Publisher/DOI 10.1609/icaps.v30i1.6739](https://ojs.aaai.org/index.php/ICAPS/article/view/6739); [arXiv:1802.08705](https://arxiv.org/abs/1802.08705).
- Contribution: Integrate symbolic planning with black-box continuous samplers through declaratively specified streams.
- Domain: Manipulation and multi-robot surveying.
- Learned component: None required by the formulation; samplers and planners supply geometric reasoning.
- Execution/control: Plan action sequences and continuous parameters, including grasps, inverse kinematics, and trajectories.
- Verification/recovery: Stream-certified predicates and constraint tests establish modeled feasibility; algorithmic completeness statements depend on stated assumptions. This is not automatically a physical-world safety guarantee.
- Evaluation scope: Three simulated planning domains and four real PR2 tasks. Section 9.1 explicitly describes open-loop execution after initial-state observation and planning.
- Exact difference from MISE: MISE's registered graph and bounded candidate selection are much narrower than general task-and-motion planning. Its camera-guided runtime verification does not inherit PDDLStream's formal planning properties.

Evidence anchors: [full text v5](https://arxiv.org/html/1802.08705v5), §§3–4 (semantics), §§5–8 (algorithms), §§9–9.1 (evaluation), Appendix A (theory and assumptions).

### H09 — Blended reactive planning with behavior trees

- Citation/source: Michele Colledanchise, Diogo Almeida, and Petter Ögren, *Towards Blended Reactive Planning and Acting using Behavior Trees*, ICRA 2019. [arXiv:1611.00230](https://arxiv.org/abs/1611.00230); [DOI 10.1109/ICRA.2019.8794128](https://doi.org/10.1109/ICRA.2019.8794128). The preprint originated in 2016; inspected revision v2 is from 2018.
- Contribution: Build and extend reactive behavior trees by planning from conditions and action descriptions.
- Domain: Mobile manipulation and bimanual assembly.
- Learned component: None required in the proposed construction.
- Execution/control: Condition, action, sequence, and fallback nodes combine with pre/postcondition-based planning and action refinement.
- Verification/recovery: Runtime conditions enable repeating undone actions, skipping externally completed actions, and extending the tree when new obstacles invalidate conditions.
- Evaluation scope: V-REP simulations of a KUKA Youbot and ABB YuMi cellphone assembly, including transfers between grippers. These are not reported as physical-robot experiments in §VI.
- Exact difference from MISE: MISE uses a bounded registered DAG and learned boundary authorization, not online behavior-tree synthesis. Reactive execution, pre/postconditions, bimanual coordination, and recovery are established ideas rather than standalone MISE novelty.

Evidence anchors: [full text v2](https://arxiv.org/html/1611.00230v2), §§III–V (semantics and algorithm), §§VI-A–VI-B (simulated scenarios).

### H10 — B2FF

- Citation/source: Suyeon Shin, Juwon Kim, Hyeonbin Park, Hyunseo Kim, Hyundo Lee, Hyung-Sin Kim, and Byoung-Tak Zhang, *Back to the Familiar Future: Failure Recovery for VLA Policies via Pre-Imagined Milestone Selection*, June 2026 preprint. [arXiv:2606.09258](https://arxiv.org/abs/2606.09258); no accepted venue is asserted here.
- Contribution: Recover by selecting a future image generated before execution as a visual target for a frozen foresight VLA.
- Domain: LIBERO manipulation and real tabletop recovery tasks.
- Learned component: Frozen action-generating VLA plus a separately trained recoverability selector; frozen VLA does not mean training-free recovery.
- Execution/control: The VLA generates motor-action chunks conditioned on the selected fixed milestone.
- Verification/recovery: Main injected-failure comparisons align entry with perturbation timing; a separate online variant uses a proprioceptive detector.
- Evaluation scope: Standard/failure-injected LIBERO and 90 real recovery trials after selector tuning. Irreversible and severe perception failures are excluded from scope.
- Exact difference from MISE: B2FF changes visual conditioning of learned motor generation; MISE gates deterministic skills and uses predefined correction candidates. Its recent recovery results preclude broad claims that frozen learned components plus recovery are new.

Evidence anchors: [full text v1](https://arxiv.org/html/2606.09258v1), §§3.1–3.3 (bank, trigger, trained selector), §§4.1–4.4 (protocol and evaluation), §5 (limits), Appendices B and I (trigger and hardware details).

## Synthesis rules and remaining literature gaps

1. Closest architecture comparisons are DoReMi, SayCan/Inner Monologue, PRoC3S, REFLECT, and reactive task planning; learned bimanual policy comparisons include ACT/ALOHA and RDT-1B. Similarity is conceptual; none was reimplemented or evaluated here.
2. Learned/deterministic combinations, feedback, task graphs, constraint checking and recovery are established ideas. The strongest defensible MISE contribution is an audited task-specific system and matched analysis of its operating/failure boundaries, not priority over these concepts.
3. The literature already includes robustness and recovery studies, including recent preprints. MISE does not fill a universal “VLA failure recovery is missing” gap. It offers a specific comparison of clean compatibility, gate-only visual stops, and independently scored physical failure.
4. External validity, strong learned-policy baselines, the incremental usefulness of the gate, and recovery from gate corruption remain gaps in MISE's evidence. Do not rebrand those missing results as novelty.
5. This focused matrix is not an exhaustive priority search. Classical supervisory control/formal runtime assurance and newly released preprints should be revisited before any “first” claim; no such claim is recommended. Preprints need a publication-status and version refresh before submission.
6. No cross-paper numerical ranking is justified: success definitions, partial credit, task diversity, intervention triggers, simulator/hardware, and units differ. Preserve those distinctions in Related Work rather than writing generic capability praise.

For the final hypothesis, titles, contributions, exact limitations, narrative and three section outlines, use [paper-positioning.md](paper-positioning.md). This review authorizes no next experiment.
