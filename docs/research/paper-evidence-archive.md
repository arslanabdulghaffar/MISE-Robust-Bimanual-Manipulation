# Paper evidence archive: retrospective preservation

Prepared from research HEAD `0b12af567f6823d43ecd19883000e1a17832ea54` on 2026-09-29. This is an evidence-preservation step authorized after the Phase-6 synthesis, not a new experiment. It uses saved text records, read-only byte hashing, Git-history inspection and arithmetic on existing outcomes. No simulation, policy inference, training, model unpickling or experimental runner was executed. No original result, code, protocol, dataset or model file was changed.

The accompanying [archive manifest](../../artifacts/research/paper_evidence_archive_manifest.json) is the exact original-file allowlist: `files[].path`, `bytes` and `sha256`. It designates **78 existing text files, 3,357,479 bytes**, for preservation at their original repository-relative paths, together with the two new archive documents. All 78 were absent from the tracked tree and retained `git log --all` path history at the starting HEAD. Their bytes, including CSV line endings and historical metadata inconsistencies, must be retained unchanged. No replacement outcomes or reconstructed logs are supplied.

Once this set is included in the archive commit, the numerical sources below become available in a fresh clone. The “local-only” descriptions in the unchanged [Phase-6 matrix](paper-evidence-matrix.md), [recovery audit](paper-recovery-evidence-audit.md) and [VLA audit](paper-vla-evidence-audit.md) correctly describe their earlier cutoff; this note supplies the later archival status. Repository membership is independently verifiable with `git show <archive-commit>:<path>` and the manifest's SHA-256 values. The manifest author did not stage or commit the files and does not invent a resulting commit identifier.

## Preservation inventory

| Group | Original files | Original bytes | Numerical provenance retained |
| --- | ---: | ---: | --- |
| Main recovery comparison and ablation | 9 | 1,946,657 | Baseline/comparison JSON and CSV, candidate-ablation JSON, environment record and three console logs |
| Historical recovery revisions | 4 | 178,189 | Earlier matched ten-seed comparison and post-optimization evaluation, each JSON/CSV |
| Negative unconditional-perception diagnostic | 1 | 226,770 | All four severity conditions, including every failure |
| Full-task ACT development | 6 | 37,907 | Two smoke JSONs, two training manifests and two JSONL training logs |
| Legacy Intel prototype parity | 1 | 9,394 | Export manifest, checkpoint/IR hashes and 30 saved parity sample records |
| Mug ACT evaluations | 8 | 80,983 | Four complete result/manifest pairs, including unsuccessful variants |
| Historical family-stress studies | 8 | 759,416 | Four complete result/manifest pairs and per-condition outcome rows |
| Mug ACT training/export identity | 9 | 79,102 | Three models' training manifests, training logs and export manifests |
| Full-task demonstration metadata | 32 | 39,061 | Dataset manifest, summary and 30 per-episode JSON records |
| **Total** | **78** | **3,357,479** | Exact path-by-path hashes in the accompanying manifest |

These groups map to matrix A/B (recovery), C/D historical context, O (prototype Intel parity) and P (ACT boundary). Later severity, visibility-fallback, fork, handoff, dwell and VLA study records were already committed and are not duplicated or changed. The archive also keeps the negative unconditional-perception record cited by the recovery audit; its presence is not endorsement of that intervention as a valid oracle ceiling.

## Verified numerical chains

### Recovery and registry restrictions

Primary originals are [recovery comparison](../../artifacts/research/recovery_comparison_100.json), [adaptive baseline](../../artifacts/research/baseline_100.json) and [candidate ablation](../../artifacts/research/recovery_candidate_ablation_100.json). Across seeds 2001–2100, independent full-task successes remain **15/100 none, 15/100 blind retry, 96/100 adaptive, 86/100 direct-only and 93/100 cautious-only**. All 500 comparison/ablation rows report no direct object-state writes. Recovery attempts total 0, 84, 94, 84 and 84 respectively in that ordering.

The baseline's 100 adaptive rows equal the comparison's adaptive rows after excluding wall time and variant label; they are corroboration, not an extra 100 independent trials. All three original arms have equal per-seed randomization objects. The four archived CSVs match all 440 corresponding JSON endpoint rows; the three console logs match all 600 baseline/comparison/ablation endpoint rows. These duplicate formats are corroborating records, not additional experimental units.

| First → second, paired by seed | Both / first only / second only / neither | Exact two-sided McNemar p |
| --- | --- | ---: |
| None → adaptive | 15 / 0 / 81 / 4 | 8.271806125530277e-25 |
| Blind → adaptive | 15 / 0 / 81 / 4 | 8.271806125530277e-25 |
| None → blind | 15 / 0 / 0 / 85 | 1 |
| Direct-only → adaptive | 86 / 0 / 10 / 4 | 0.001953125 |
| Cautious-only → adaptive | 93 / 0 / 3 / 4 | 0.25 |
| Direct-only → cautious-only | 85 / 1 / 8 / 6 | 0.0390625 |

These arithmetic checks reproduce the Phase-6 audit and do not add preregistered analyses. The entire-registry restriction, removal of the default fork candidate, absence of persistent recovery-memory learning, exploratory multiplicity and single-task simulation qualifications remain unchanged.

The [older matched comparison](../../artifacts/evaluations/recovery_matched_seeds.json) retains 9/10 none/blind and 10/10 adaptive on seeds 1001–1010. The distinct [post-optimization record](../../artifacts/evaluations/full_task_post_recovery_optimization.json) retains 10/10. Do not pool either with the 100-seed experiment. The [unconditional-perception diagnostic](../../artifacts/research/perception_ceiling_100.json) retains 0/100 at each severity, not evidence of a valid upper bound.

### Full-task ACT: offline fit does not establish execution

[V1 smoke](../../artifacts/eval/full_task_smoke_63000.json) and [V2 smoke](../../artifacts/eval/full_task_v2_smoke_63000.json) both use seed 63000. Each records `controller_done=true`, `controller_failure=null`, `full_task_success=false`, 4,131 actions and approximately 139.3 simulated seconds. These are two development models in one retained environment, not two independent environment trials or a strong matched state-of-the-art baseline.

Each archived training log has 32 saved validation evaluations and 7,050 validation observations per row. Minimum `validation.action_mae_rad` is **0.010068129997836954 at step 8000 for V1** and **0.009804490870970305 at step 7250 for V2**. These minima are validation fit, not held-out task-success evidence. The [dataset summary](../../data/full_task_v1/summary.json), [manifest](../../data/full_task_v1/manifest.json) and all 30 per-episode metadata JSONs agree: 20/20 training, 5/5 validation and 4/5 test demonstrations succeeded; the failed test remains present. Validation metadata sums to 7,050 observations.

Neither saved full-task smoke binds an exact model path, checkpoint hash, training step or evaluated-source hash. The manifest records current checkpoint/latest byte identities without loading them, but those hashes cannot retrospectively certify which weights produced the saved outcomes. This gap remains after archival.

### Separate mug ACT evidence

The archived result/manifest pairs under `artifacts/learned_checks/` retain:

| Study directory | Independent mug success | Success seeds |
| --- | ---: | --- |
| `final-f32-audit` | 2/10 | 40000, 40005 |
| `refined-validation` | 1/5 | 30003 |
| `validation-temporal5` | 0/5 | None |
| `context-heldout-50000` | 10/10 | 50000–50009 |

The original committed [historical summary](../evidence/final-audit-experiments.json) and [action-context summary](../evidence/learned-act-context-validation.json) match the archived aggregate/manifest hashes. Every one of the 30 local per-case trace files matches its archived aggregate hash, and its complete `result` object equals the corresponding archived `attempts[]` object. Thus all scored per-episode outcomes and physics summaries are preserved without duplicating the full joint/action time series.

The three model checkpoints and their OpenVINO IR files match the historical export hashes; the new manifest records their identities. This provides a stronger checkpoint linkage than the full-task smokes. It does not convert nominal mug success into full-table success, broader robustness or hardware evidence. The additional console smoke at seed 50010 remains supported by the previously committed summary only; no separately named raw record was located in a bounded filename search.

### Historical stress and Intel parity

The four archived historical stress result/manifest pairs retain **18/50, 24/50, 5/10 and 29/50** condition successes. They involve respectively 10, 10, 2 and 10 unique seeds repeated across five perturbation families and different historical revisions. All aggregate counts match the per-condition rows. The newest historical family result remains lighting 9/10, background 10/10, physical 10/10, shape 0/10 and combined 0/10. The saved summary's manifest hash matches. These records are not one pooled independent trial set or a clean isolated intervention sequence.

The archived [prototype export manifest](../../artifacts/models/vla_planner_v1/openvino/model_manifest.json) preserves all 30 samples: Torch and OpenVINO class predictions agree and match the recorded labels on every sample; maximum absolute logit error is **2.86102294921875e-6**. Current checkpoint/XML/BIN bytes match its historical hashes, and the [already committed Intel benchmark](../evidence/intel/intel_vla_openvino_benchmark.json) retains its original SHA-256 `a71f3b2f4d70e3693ddd090aa7c740622f6c8f6d5c37c515117b11d2627b838c`. This is prototype export parity, not a rehabilitated clean accuracy estimate or matched deployment latency for later Phase-4/5 checkpoints.

## Source identity and unresolved provenance

The machine-readable manifest lists matching retained source commits and current committed support hashes. The main recovery controller hash `cd15a818…` matches `src/mise/full_task.py` at `1edc841`; the evaluator `daaff764…` and supervisor `65705131…` also have retained matching contents. Historical mug controller and evaluator hashes likewise match retained revisions. A matching historical blob attests source availability, not prospective freezing or complete reproduction of the environment.

The old ten-seed recovery controller hash `2a4fcd5d…` has no match in the scanned retained `src/mise/full_task.py` path history, although its evaluator and supervisor do. The candidate-ablation result lacks an embedded source-hash map; its script and console log supply context, not a cryptographic executed-code binding. These limitations are recorded rather than repaired by guessing or rerunning.

The environment log predates the main runs and records Python 3.12.3, NumPy 2.4.4, MuJoCo 3.13.0, Torch 2.14.0+cu130 and an H100 NVL. Initial protocol/script commit `c026d68` at 2026-09-18 20:15:36 UTC follows the saved baseline/comparison/ablation creation timestamps. Retrospective preservation does not establish prospective preregistration. Original `predeclared` flags and other historical metadata are retained verbatim, not independently promoted into stronger claims.

## Deliberately omitted reproduction assets

This is a numerical-evidence archive, not a complete executable replication package:

- Sixteen verified model/checkpoint/IR files total **686,590,580 bytes** and remain local. Exact paths, sizes, hashes and historical-versus-current identity status are in `omitted_assets.model_assets`.
- Thirty verified mug trace JSONs total **25,450,485 bytes** and remain local. Their hashes and complete scored result objects are already represented by the archived result files; full time-series reanalysis still needs those traces.
- Thirty full-task demonstration NPZ files total **3,271,497,111 bytes** and remain local. They were not read or unpacked. Archival of their metadata supports reported counts, not training-data reproduction from a fresh clone.
- Historical scene/source snapshots, mug demonstration arrays, caches and other non-cited local runs are not exhaustively archived. Original manifests retain the available source/data identities. The six unrelated untracked files are excluded and were not opened or changed.

No numerical discrepancy was found in the checked claims. The resolved gap is access to the exact saved numerical records. Remaining gaps concern historical executed-source/weight linkage, prospective timing, omitted reproduction assets, narrow experimental scope and the previously stated scientific limitations. None is resolved merely by adding files to Git.
