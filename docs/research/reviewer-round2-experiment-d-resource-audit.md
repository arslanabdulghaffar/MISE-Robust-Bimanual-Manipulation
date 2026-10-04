# Experiment D: static seed, population and resource audit

Status: **DRAFT_NOT_EXECUTION_READY**. This document estimates a future study; it authorizes no collection, simulation, training, inference, outcome analysis, or resource procurement. Historical A/B data and all paper files are unchanged.

Base: `000e0356926a20afac124aafaa574efbb5c46c91`; scientific cutoff: `16166b661d4d593e43d005cb24e2e7f35fc6487f`. The executable used here is a **standard-library plus safe-YAML metadata auditor**, [audit_reviewer_round2_resources.py](../../scripts/audit_reviewer_round2_resources.py). It reads committed text and recorded clocks/file sizes, not model weights or simulator state payloads. Its machine-readable [seed/resource audit](../../artifacts/research/reviewer_round2_experiment_d_seed_audit.json) preserves the complete scanned inventory, Git blob IDs, hashes, seed references, exact timing records and planning arithmetic. Every timing/metadata payload used for arithmetic is first verified byte-identical to its committed baseline blob using SHA256; the verification list is archived. Arithmetic averages of operational clocks are not new scientific outcome estimates.

## 1. Candidate seeds: registry first, allocation second

The audit covers **7,914 committed text files, 489,837,141 bytes**, at the fixed v0.5 HEAD. This includes every committed research protocol, manifest, historical seed-audit/registry and manuscript seed record, as well as other tracked text/configuration/code that could reveal prior use. All committed filenames, including binary-asset filenames, are checked for seed identifiers without opening binary payloads. JSON and safe-loaded YAML/YML share a recursive seed extractor for scalar/list/map IDs, nested registries, multiline source-seed lists, numeric seed-map keys and inclusive first/last, start/end and min/max range endpoints. Seven pure fixtures cover multiline YAML, nested ranges/lists, numeric keys, aliases/cycles and the shared JSON path. Numbers on seed-related prose/code lines are additionally conservatively excluded. **6,349 JSON, 36 YAML and 2 YML files parsed successfully, with zero structured or YAML parse errors.** Every parsed YAML path and separate YAML error fields are archived; no parse error is silently ignored. All **1,226** metadata payloads subsequently used for timing/provenance arithmetic matched their committed baseline bytes before use. The six protected unrelated untracked files are excluded before reading or hashing.

This is a conservative **retained-repository** reservation check, not proof that no undocumented external run has ever used a number. The scanner does not distinguish a draft reservation from execution for purposes of exclusion. That matters here: [deferred Experiment C](../../eval/research/recovery_ranking_protocol_draft.yaml) already proposes **13001–13100**. Those numbers are excluded even though C has not been executed. They must not silently become D's population.

Allocation rule: starting with the next thousand-block after the completed primary A/B block ending at 12030, choose the first `x001`-starting 200-number block with no collision in the conservative registry; choose a separate later `x001`-starting 50-number block for D2. This gives:

| Purpose | Candidate allocation | Status |
|---|---|---|
| D1 training | 14001–14100, 100 sources | Proposed, not collected |
| D1 validation | 14101–14130, 30 sources | Proposed, not collected |
| D1 final test | 14131–14180, 50 sources | Proposed, not collected |
| D1 additional capacity for an author-selected larger design | 14181–14200 | **Unassigned**, not replacements |
| D2 recommended matched evaluation | 15001–15030, 30 environments | Proposed, not collected |
| D2 additional capacity if 50 is selected before execution | 15031–15050 | **Unassigned**, not replacements |

The D1 200-number capacity, D2 50-number capacity, historical exclusion set and all three preferred D1 splits are mutually disjoint. The full integer lists are in the JSON artifact. No source is replaced after assignment. A later author choice of a different population size must freeze its entire split before collection; these capacity rows do not authorize adaptive expansion or filling missing cells.

## 2. Population-size trade-off

Four branch records per reached source are planned: B3 sham/disturbance and B5 sham/disturbance. Two original-source boundary captures are provenance/observability records, **not extra training examples**. Counts below are assignment ceilings, not promises of reached boundaries, usable states or balanced physical-validity classes.

| Assigned sources | Training / validation / final test | Maximum branch records | Maximum native RGB captures including source captures | Test-source planning rate half-width |
|---:|---|---:|---:|---:|
| 120 | 70 / 20 / 30 | 480 | 720 | 17.89 percentage points |
| 150 | 80 / 30 / 40 | 600 | 900 | 15.50 percentage points |
| **180** | **100 / 30 / 50** | **720** | **1,080** | **13.86 percentage points** |
| 200 | 110 / 30 / 60 | 800 | 1,200 | 12.65 percentage points |

The half-width is the simple worst-case binary-rate planning expression `1.96 × sqrt(0.25 / n)`. It is **not** a computed Experiment-D interval, bootstrap result, power analysis, guarantee about class-conditional denominators, or interval for the paired factorial effect. At 30/40/50/60 independent source opportunities, zero events would imply one-sided exact 95% binomial upper-rate planning bounds of 9.50/7.22/5.82/4.87%, respectively. These planning illustrations assume one independent Bernoulli opportunity per source; actual paired, clustered, class-stratified endpoints require the separately drafted estimator. Correlated branches, fitting seeds and image transforms do not multiply `n`.

**Recommend 180 (100/30/50)** as the smallest of these designs that retains 100 training source clusters and 50 held-out test clusters without shrinking validation below 30. This is a transparent feasibility/precision judgment, not a claim that 100 training sources guarantee learnability or that 50 tests have a particular power. The 150-source option offers a modest resource saving at the cost of fewer training and test sources; 200 improves the simple rate half-width by only about 1.21 percentage points while adding collection/storage. If a narrow effect size is the required journal claim, none of these planning calculations establishes adequate power. Do not alter the allocation after seeing D outcomes.

The preferred design has at most 400 training, 120 validation and 200 final-test branch records. Actual validity class counts are unknown. Missing/unreached/indeterminate states remain in the assigned split; no replacement and no success-conditioned removal are allowed. Primary-inference completeness gates are in the protocol. These ceilings must not be cited as observed denominators.

For D2, recommend **30 new matched environments × 2 progress panels × 5 fitting seeds × 3 contrast conditions = 900 episodes**. Fifty environments would require 1,500 episodes, a 66.7% increase, and remains an alternative for author selection before execution. Thirty environments do not establish equivalence or rare-failure safety. D1 and D2 answer different questions and do not share sources.

## 3. Training provenance: all ten existing fits

Every row below was read from its committed `training_provenance.json`, linked through the full path and SHA256 in the JSON audit. The shared recorded accelerator is **NVIDIA H100 NVL MIG 3g.47gb**; Python 3.12.3, CUDA 13.0 and Torch 2.14.0+cu130 are recorded. This does not establish current hardware availability or future throughput.

| Fitting seed | Existing VLA training seconds | Existing image-only training seconds |
|---:|---:|---:|
| 42 | 311.362744 | 138.399684 |
| 123 | 292.188844 | 53.798768 |
| 2026 | 191.342184 | 61.330434 |
| 3407 | 213.933063 | 54.208393 |
| 7777 | 165.040156 | 55.767024 |
| Total | 1,173.866991 | 363.504303 |

Sources: [VLA recipe](../../eval/research/vla_reproducibility_five_seed_protocol.yaml), [image-only authorization](../../eval/research/useful_veto_training_authorization_v2.yaml), VLA records under `artifacts/models/vla_planner_multiseed/seed_{seed}/`, and image-only records under `artifacts/models/reviewer_useful_veto_v1/image_only/seed_{seed}/`.

The existing VLA has 11,415,623 parameters, 8,382 training records, 12 epochs, batch 128 and 792 optimizer updates (66 batches × 12). The image-only model has 11,376,198 parameters, 2,794 deduplicated training images, 12 epochs, batch 128 and **264 recorded optimizer updates**. Their wall-time difference is not a controlled language-cost estimate: their inputs/populations, update counts, model implementations and startup costs differ. No validation outcome is used here to choose augmentation or disturbance mechanisms.

Proposed D1 uses 20 new fits: four factorial cells × the same five fitting seeds. At the maximum 400 training records, batch 32 gives 13 updates/epoch and **156 updates/fit** at 12 epochs, identically budgeted across factorial cells. D2 adds five full-progress augmented fits retaining the original 792-update recipe. The five frozen VLA and five frozen image-only references require no retraining. Twenty-five new fits are feasible on the recorded timing scale; there is **no resource justification for reducing the five-seed panel**. If a smaller panel were nevertheless chosen, it would be a different author-approved scientific design, not an automatic fallback.

## 4. Measured timing anchors and scopes

The following are clocks already recorded in historical artifacts, not new benchmarks:

- **Recovered A source/branch workers:** 26 completed sources, four continuations each. Source-record wall clocks total 2,811.749485 s. Their process-completion telemetry totals **3,248.773438 s**, matching [the recovery audit](../../artifacts/research/reviewer_useful_veto_recovery_v1/operations/collection_recovery_audit.json). The larger process clock includes initialization and lifecycle overhead omitted by the narrower source clock. Use the larger scope for resource planning.
- The 104 saved A branch-generation clocks total 775.289672 s, mean 7.454708 s. The 104 continuation clocks total 731.823050 s, mean 7.036760 s and maximum 14.851329 s. Subtract each source's own four continuation times from its process-completion clock: residual minimum/mean/maximum **83.136117 / 96.805784 / 106.022882 s**. This residual includes source traversal, snapshots, branch construction, native captures and process overhead. It is a planning proxy for D1 source collection without four terminal continuations; it is not a newly measured D1 implementation.
- **B episode body:** 478 committed recovered episode records have `result.wall_seconds`, mean 11.956885 s, total 5,715.391107 s. These exclude important worker lifecycle costs, so they are not used alone to budget D2.
- **B process lifecycle:** 477 normal-exit, valid-completion parent records contain wall clocks, mean **24.030598 s**, minimum 8.556196 s and maximum **134.661484 s**. This is a timing-record cohort, not a scientific denominator or revision to the 479 completed B episodes. The count differs because one retained integrity-stop worker did not exit normally and the original initial ungated execution is outside these recovered worker directories.
- For a full-length planning reference, the 299 available clean/moderate lifecycle records have mean about **26.79 s**. Expected D2 cost uses these conditions rather than assuming that the augmented strong-contrast gate will retain the historical short stopping time. This choice concerns runtime only; it predicts no D2 success or rejection outcome.
- Existing A inference/control stage: 70.376147 s for the ten-model 197-state panel; synchronized prediction means are approximately 3.945–5.676 ms for VLA and 42.437–43.313 ms for image-only, with different guarded-runtime overheads. [Timing scope](useful-veto-study.md) includes preprocessing/transfer/forward/decoding for the individual calls, excludes rendering/model loading for those call means, and does not imply edge-device latency.
- The historical dense, three-camera fresh-trajectory collector took **22,853.866978 s for 25 assigned sources** ([saved metadata](../../artifacts/research/vla_fresh_holdout_five_seed.json)). It is not the boundary-only collection method proposed for D. Requiring dense three-camera recordings later would invalidate the boundary-only timing/storage budget.

No completed-bootstrap runtime suitable for D's proposed source-cluster analysis was located in the required saved records. A's 0.458444 s analysis-stage clock is **not** a valid bootstrap runtime: A's primary inference was withheld. The analysis allowance below is explicitly an engineering assumption, not an extrapolated statistical result.

## 5. LOW / EXPECTED / HIGH resource scenarios

All hours are **sequential wall-clock planning estimates** on broadly comparable hardware, not confidence intervals, operational deadlines or measured D costs. LOW is optimistic; HIGH is a conservative scenario, not a bound under native crashes, outages or interrupted author approvals.

| Work | LOW hours | EXPECTED hours | HIGH hours |
|---|---:|---:|---:|
| D1: 180 source collections, without final-test continuations | 4.16 | 6.05 | 10.60 |
| D3: 200 final-test branch continuations, once each | 0.29 | 0.49 | 1.65 |
| 20 D1 fits: core computation estimate | 0.18 | 0.32 | 0.68 |
| 5 D2 augmented fits: core computation estimate | 0.23 | 0.41 | 0.86 |
| **All 25 fits: allocated budget including startup/audit** | **0.50** | **1.00** | **2.50** |
| Held-out boundary inference and durable prediction logging, up to 35,000 calls | 0.10 | 0.40 | 1.00 |
| D2: 900 closed-loop episodes | 5.20 | 8.37 | 33.67 |
| Analysis and result-integrity allowance | 0.05 | 0.25 | 1.00 |
| **Preferred sequential total** | **10.30** | **16.56** | **50.42** |

The total includes the allocated training row, **not both that row and the two core-training estimates**. D1 collection and D3 continuations are separately costed so 130 train/validation sources are not charged for unneeded terminal branch continuations. Sources may still run their single baseline traversal to its planned stopping point for collection integrity; no extra training example is created by doing so.

Formulas and assumptions:

1. D1 collection = 180 × minimum residual / mean residual × 1.25 / maximum residual × 2, divided by 3,600, respectively. The 25% expected allowance and 2× high factor cover unmeasured new sealing/physical-trace overhead and operating variation. They are assumptions, not fitted quantities.
2. D3 = 200 × mean A continuation × 0.75 / mean × 1.25 / maximum × 2, respectively. Every planned final-test continuation runs once under the frozen schedule/control system regardless of monitor decision; later stop-on-reject comparisons use the prespecified descriptive decision/outcome table, not fabricated successful stopped branches. These estimates exclude additional permanent-stop replay episodes.
3. D1 fits = 20 × legacy VLA minimum/mean/maximum training seconds × `156/792`, with overhead multipliers 1/1.25/2. This is conservative update-count scaling, **not** a throughput benchmark for batch 32. It cannot prove exact scaling of startup, batch size, image augmentation or binary-head cost. D2 fits = 5 × the same VLA clocks with 1/1.25/2 multipliers. Rounded allocated training hours add startup/integrity headroom.
4. Inference ceiling = 200 final-test branch records × 5 prespecified contrast factors × (20 D1 models + 10 original/augmented D2 progress models) = **30,000** calls; adding the five frozen image-only diagnostic references gives **35,000**. The 0.10/0.40/1.00 h allocation brackets historical call and stage-level timings with logging/model-loading allowance. It is not authority to perform any of those calls now.
5. D2 LOW = 900 × minimum clean/moderate lifecycle time; EXPECTED = 900 × mean clean/moderate lifecycle time × 1.25; HIGH = 900 × maximum recorded normal-completion lifecycle time, divided by 3,600. Keeping every HIGH episode at the historical maximum is deliberately cautious. No assumed future early stopping is used to lower expected cost.
6. Analysis = 0.05/0.25/1.00 h unbenchmarked engineering allowance for the drafted bootstrap, integrity checks and export. This phase does not execute any outcome bootstrap or hypothesis test.

For **50 D2 environments / 1,500 episodes**, closed-loop cost becomes **8.66 / 13.96 / 56.11 h**; keeping the other preferred work fixed gives approximately **13.76 / 22.14 / 72.86 h** total. The extra 20 D2 sources are not replacements and cannot be added after inspecting the first 30 outcomes.

## 6. Storage, memory and parallelism

Storage units here are decimal GB; 1 GB = 1,000,000,000 bytes. Historical A snapshot descriptors record **52 payloads**, approximately 221.913–222.248 MB each, mean **222,079,912 bytes**. Those payload bytes are recorded metadata, not recompressed or deserialized by this audit. Retaining **two original-source snapshots per D1 source** therefore costs:

| Population | Two source snapshots/source, mean-size planning GB |
|---:|---:|
| 120 | 53.30 |
| 150 | 66.62 |
| 180 | **79.95** (74.46 GiB) |
| 200 | 88.83 |

Historical checkpoint file sizes are 45,750,680 bytes per VLA and 45,592,507 bytes per image-only checkpoint. Twenty-five comparable new selected checkpoints require about **1.144 GB**; exact D1 head size has not yet been implemented. The proposed immutable improving-epoch retention rule also preserves each newly selected epoch and records the selected identity/alias. Its worst case of 12 retained epoch copies per fit would consume roughly **13.7 GB** before optimizer state. The LOW storage scenario approximates selected weights only; EXPECTED/HIGH allow increasing numbers of immutable improvements, with HIGH covering all 12 per fit. The historical A committed native images/metadata for 26 recovered sources total 9.68 MB; the recovered B tracked worker namespaces total 211.44 MB. D's required physical traces may be larger than these historical metadata-only envelopes, so proportional image/JSON extrapolation alone is not a sufficient disk budget.

Recommend **85 / 95 / 110 GB primary working storage** for the preferred design, LOW/EXPECTED/HIGH, dominated by the 79.95 GB source snapshots plus immutable improving/selected checkpoints, native captures, complete retained physical traces, per-worker journals and bounded staging/failed-worker archives. These are capacity allowances, not measurements of a future implementation. Add **another 85 / 95 / 110 GB off-host or separate-volume backup capacity**; it is not included in the primary figures. If both copies occupy one volume, budget 170 / 190 / 220 GB. Large snapshots/checkpoints should use the planned private artifact namespace and a committed checksum/retrieval manifest, not uncontrolled Git blob duplication.

For 180 sources, do **not** silently retain four additional branch snapshots per source. D3 continuations are performed once during final-test branch collection and preserved as traces/results, so extra final-test branch payloads are unnecessary under this proposal. Four extra branch snapshots for each of 50 test sources would add approximately **44.42 GB** and requires a new resource decision; six payloads for every source would approach 240 GB. Full dense multi-camera video and arbitrary repeated crash copies are likewise outside this budget. Preservation of whatever is actually created remains mandatory; a storage estimate never authorizes deleting existing evidence.

Historical A worker peak RSS was approximately 5.11–5.22 GB; the recorded container limit was 53.69 GB. B used isolated one-environment workers and had a prior native-runtime lifecycle failure. Do not infer safe concurrency merely by dividing memory capacity by one worker's peak.

- On the same device, retain **sequential physical workers** and **sequential GPU fits/inference** until separately authorized commissioning establishes otherwise. Do not overlap renderer/simulator workers with GPU training on that device as an untested optimization.
- Pure manifest/hash checks and document preparation may run concurrently when they do not modify an active sealed directory. Hashing large snapshots competes for I/O and is already an allowance, not free time.
- Independent fitting-seed runs are scientifically parallelizable only on separately provisioned equivalent resources with identical frozen recipe, isolated RNG/output directories and complete provenance. This estimate assumes no such extra devices and credits no parallel speedup.
- Training follows train/validation collection and its integrity seal. Final-test collection/evaluation follows final recipe/checkpoint sealing and author authorization. D2 held-out evaluation follows the frozen augmented fits; the final test must never guide augmentation bounds or checkpoint selection. Analysis follows completeness/integrity gates. No unfinished or orphan state is silently retried.

Development effort, code review, future commissioning, author review waits, data transfer, machine outages and crash-recovery amendments are not charged as scientific runtime above. They can dominate calendar time. No launch command, model import, inference, simulator construction or statistical outcome computation was executed to produce this audit.
