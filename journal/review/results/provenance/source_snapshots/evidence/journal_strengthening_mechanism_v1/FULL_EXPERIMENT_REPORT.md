D5 repair-conditioned monitoring in MISE

Executed {'dev': 4, 'train': 600, 'val': 100, 'test': 400, 'ood': 100} source resets by split, with {'dev': 12, 'train': 1800, 'val': 300, 'test': 1200, 'ood': 100} assigned forced-intervention trajectories across reached boundaries. Four additional P2 qualification branches on two repeated development sources and five development interface-test branches on one of the four development sources. The latter used a forced reject threshold to exercise both learned policy paths. Full counts include common diagnostics on all three in-distribution conditions at collection. Policy and diagnostic comparisons use the prespecified cohorts. Thirty new trained heads form six variants by five paired seeds. One separate development timing fit was discarded. The 19,600 final assigned branches each have a terminal receipt. The portable checker verifies zero missing or duplicate cell identities. Initial collector serialization and worker rotation affected development collection; partial source folders and restart records were preserved. No GPU training or external uploads.

Primary executed mild completion contrasts. Differences and intervals in percentage points.

| Comparator for M4 recovery | Sources | Effect | Family-adjusted Hoeffding | Nominal bootstrap |
|---|---:|---:|---:|---:|
| M3-aux_repair | 400 | +0.00 | [-14.80, +14.80] | [+0.00, +0.00] |
| M4_stop | 400 | +96.00 | [+81.20, +100.00] | [+93.75, +98.00] |

Contrasts average five paired fit differences within each of 400 sources. The two Hoeffding bounds jointly cover at least 95% under the independent-source model. The nominal bootstrap is a sensitivity analysis. The matched control is M3-aux with identical current and causal observations, component losses and training recipe. Only its decision head and independently selected validation threshold differ.


Among 2716 cross-history pairs with current validity after forced mild correction, nearest 32×32 RGB mean absolute difference was 0.00017 versus a median 0.00073 on [0,1]. Full-resolution difference for sources 1848438562 and 1818676440 was 0.00029. This selected resemblance cannot prove indistinguishability.

Conjunctive authorization improves completion over the matched direct head. The population-level direction is direction unresolved.
Bounded recovery improves completion over stopping. The population-level direction is supported conditionally.

Common-state mild post-motion scores below are descriptive. Each fit sees the same physical records. Denominators pooled across fits count repeated decisions.

| Model | Accept valid | Reject invalid | Balanced accuracy |
|---|---:|---:|---:|
| M0 | 0/1940 | 60/60 | 0.500 |
| M1 | 1940/1940 | 25/60 | 0.708 |
| M2 | 0/1940 | 60/60 | 0.500 |
| M3 | 1940/1940 | 25/60 | 0.708 |
| M3-aux | 1940/1940 | 25/60 | 0.708 |
| M4 | 1940/1940 | 25/60 | 0.708 |
| P2 | 388/388 | 0/12 | 0.500 |
| P3 | 0/1940 | 60/60 | 0.500 |
| det_history | 388/388 | 5/12 | 0.708 |
| knn | 388/388 | 5/12 | 0.708 |
Repair coverage, snapshot (M1 minus M0) changed observed mild post-motion balanced accuracy by +20.83 pp.
Repair coverage, temporal (M3 minus M2) changed observed mild post-motion balanced accuracy by +20.83 pp.
History, no repair exposure (M2 minus M0) changed observed mild post-motion balanced accuracy by +0.00 pp.
History, repair-inclusive (M3 minus M1) changed observed mild post-motion balanced accuracy by +0.00 pp.
Structured versus direct authorization (M4 minus M3-aux) changed observed mild post-motion balanced accuracy by +0.00 pp.

| Mild policy | Completed / assigned | Invalid authorizations / assigned | Evaluator violations / assigned |
|---|---:|---:|---:|
| M4_repair | 1920/2000 | 35/2000 | 5/2000 |
| M4_stop | 0/2000 | 0/2000 | 0/2000 |
| M3_repair | 1920/2000 | 35/2000 | 5/2000 |
| M3-aux_repair | 1920/2000 | 35/2000 | 5/2000 |
| P3 | 21/2000 | 39/2000 | 0/2000 |
| P0 | 391/400 | 400/400 | 0/400 |
| P2 | 387/400 | 12/400 | 1/400 |
| det_history | 384/400 | 7/400 | 1/400 |
Controller-plus-evaluator success differed from independent physical success on 0 assigned cells. Primary analysis follows the registered combined endpoint.

P2 adds calibrated vision and a pre-disturbance reference. P3 uses historical single-RGB V0 checkpoints. P0 continues on schedule. The history-augmented deterministic comparator uses the same permitted handoff records as the temporal heads. Each recovery-capable policy has the same selector. Differing exposure after a stop precludes a safety interpretation.

Held-out wrist displacement was executed on 100 independent reset lineages. Completion by policy was M4_repair 22/500, M4_stop 6/500, M3_repair 20/500, M3-aux_repair 24/500, P3 0/500, P0 94/100, P2 92/100, det_history 91/100. This is a single disturbance mechanism in the same robot/task graph.

# Augmented fit 42 and strong contrast

All five augmented checkpoint hashes and configurations passed the historical loader. On the 20-source D2 confirmation archive, the fit-42 phase-6 minus phase-5 logit ranged from −8.213 to −8.158 clean, +1.223 to +1.772 under strong contrast, and −7.930 to −7.868 under defocus. All 20 strong-condition phase-5 decisions predicted 6. Each other augmented fit had a negative 6-minus-5 margin on all 20 strong records. Seven-class routing permits the eligible phase and the largest eligible completed ID. A phase-6 prediction at phase 5 is rejected as specified. The .25 PIL contrast transform runs once on the native gate-only RGB, followed by bilinear resize and ImageNet normalization.

Two distinct archived phase-5 PNGs from earlier visualization records were available for an additional common-image test. We independently transformed each raw frame and ran all five augmented fits. In repeated CPU FP32 execution all 20 fit/image/condition logit vectors matched exactly. The 20 CPU bfloat16 predictions agreed in argmax with FP32. Fit 42 alone switched to 6 under strong contrast on both. This precision check does not replay all historical CUDA kernels. See FIT42_REPLAYS.csv and FIT42_ARCHIVED_MARGINS.csv for hashes, margins and decisions. The confirmation phase-5 logits alone cannot reconstruct their RGB inputs.

The registry records randomized training brightness .8–1.2, contrast .7–1.3, saturation .8–1.2, with an 80% chance of applying augmentation. Exact .25 strong contrast is outside the training range. The local planner corpus has 1,068 class-5 and 1,160 class-6 training records (including repeated commands/images). The training registry binds corpus membership and per-fit augmentation draws. These checks identify a stable, model-specific decision boundary and no routing or transform defect in the inspected path. They cannot identify the responsible optimizer updates. The five-fit panel, decoder and historical results are preserved.

The class-count file hash 15d5e6da91673128ab632bfcd8f37dfd4177a64115eb7015ee407dabc8d1ff82 matches the corpus binding of all five augmented fits. Their selected epochs were 42 → 2, 123 → 2, 2026 → 2, 3407 → 2, 7777 → 2.


Historical audit boundary. D4 had 3,600 executed cells across 100 sources. P1 and P3 matched on all 1,500 paired outcomes. Mild P3 completed 15/500 and P2 94/100 with unequal information access. The 929 restored-but-stopped cells came from 94 unique sources. Only 16 archived post-correction P3 frames were replay-verified; 977 others remain unavailable. The outer launcher exit 143 cause remains unknown. D3 projected decisions over observed continuations. D2 confirmation used 20 fresh sources and the five frozen fits. D1's original interval remains withheld. Historical intervals retain their original status. Their hybrid guarantee failed; the subsequent Hoeffding sensitivity was post hoc and conditional on independent source scores.

The contribution established by these comparisons is empirical. They do not establish methodological priority, arbitrary-fit generalization, equivalence, safety, or operation on another robot. B3 would require remapping both the predicate decomposition and the handoff feature schedule, so core-preserving transfer was deferred. A faithful integrated external robot monitor, independent task transfer, and hardware validation remain missing. The narrow B5 reset distribution and conservative precision restrict a T-ASE claim. Latency includes reading retained images and shared embedding caches; downstream branch times exclude prefix generation. Failure categories and data-volume differences are reported in the tables. None of these results revises the manuscript.

Project handoff directory: /root/project/mise/docs/research/journal_strengthening_mechanism_v1. Raw source data: /root/project/mise/artifacts/research/journal_strengthening_mechanism_v1. From the extracted ZIP run python code/check.py . with Python 3.11. The check reconstructs both primary tables without MuJoCo, PyTorch or access to raw simulation assets.

Total elapsed time through report generation was 9.55 hours and GPU usage was zero hours. Local D5 raw data, preserved attempts and logs occupy 2.396 GiB. Summed policy branch wall times excluding shared prefixes were 31.58 worker-hours.

## Reproducibility and resource accounting

# Resource sizing before final evaluation
Four pilot resets took 45.9–49.0 seconds each with full compressed native snapshot. Peak process RSS 2.89 GiB. Two independent re-executions exactly matched handoff history frames, initial and B5 fingerprints and the mild pre-correction record. Four P2 qualification branches took 6.85–8.72 s per branch, excluding prefix. Wrist action executed without breaking validity on both pilot sources. This shift may be benign. Training pilot used 24 records and 400 updates in 0.96 seconds. Pilot calibration reused development data purely to benchmark throughput.
 
At 19,600 cells and 8.72 seconds each, five CPU workers imply 9.49 hours of continuation time before prefix, I/O and inference. Six or fewer CPU workers share an eight-CPU quota and 50 GB memory. One 47,488 MiB H100 NVL partition is visible. CPU training and inference consume zero GPU-hours. Starting free space 276.93 TiB, reserve 100 GiB. Four bulky pilot snapshots are retained. Reset reconstruction plus native integration arrays, controller-state fingerprints, complete history and lossless PNGs reduce representative training source storage to 1.10 MiB. Final allocation allows 20 GiB for data and receipts. Ceph free space is shared and account quota unverified.

At 400 sources the primary half-width is 14.8021 pp. The 100-source secondary cohorts have pointwise half-width 27.1620 pp for paired differences. Five fits do not multiply n. Keep the planned mild sample to detect large gains. Reduce secondary sham/strong to the first 100 paired sources; reserve a separate 100 for wrist displacement. No stopping or expansion for significance.

During collection, native renderer worker RSS grew across successive resets. The pool was rotated after 170 sealed training and 33 sealed validation sources. Five unfinished training prefixes and one unfinished validation prefix were preserved separately. Their original source assignments were retained. Subsequent collector pools recycle after six sources per worker. No completed source or study was rerun.

## Final accounting

Total elapsed time through report generation was 9.55 hours and GPU usage was zero hours. Local D5 raw data, preserved attempts and logs occupy 2.396 GiB. Summed policy branch wall times excluding shared prefixes were 31.58 worker-hours.

# Lineage audit
1204 distinct source IDs and lineages. Disjoint from frozen D4 and D2 confirmation. No frame-level splits. The nearest two resets across different splits have Euclidean distance 0.26445455 in the ten independent unit-interval draws used for object XY offsets, mass and friction (sources ('1896090295', '1879149329')). The duplicate tolerance was .001 in this normalized space. The simulator intentionally has a narrow geometry envelope, so reset distance cannot establish perceptual distinctness or independence. Every descendant retains its reset identity. Source-wise sampling and isolated environment state motivate the conditional independent-source model.

An independent scan compared the 1,204 assigned IDs to literal numeric occurrences in 42,196 live historical text, source and manifest files in the main and D1–D3 workspaces. No matches. This scan excludes private data, binary containers and unexpanded seed generators.
