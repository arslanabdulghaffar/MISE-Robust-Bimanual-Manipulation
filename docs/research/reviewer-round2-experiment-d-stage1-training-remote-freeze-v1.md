# Experiment D Stage 1: verified model-registry freeze

**PASS. All 25 scientific fits completed normally. No further scientific stage was run.**

Registry freeze commit: `513c946e8aabda016f99e4cb15409160dc79d2ac` (`Freeze Experiment D scientific model registry`). Live private `research/main` equaled local HEAD, and the exact committed registry bytes matched the local artifact.

Registry: [model_selection_registry.json](../../artifacts/models/reviewer_round2_experiment_d_v1/model_selection_registry.json)

SHA256: `8732d325724edbb634978af2dba8b109597de26527b71e5b7189a000be88ac9d` (1,751,902 bytes).

The recovery-aware [REMOTE event 472](../../artifacts/research/reviewer_round2_experiment_d_v1/stage1_ledger/000472.json) binds that freeze commit and registry. Event SHA256: `25f5ed1adc11f1ed79adbdff9562bdde8bd4b8f9dd6b21c29776e0f1f5eaaf66`. The [machine-readable remote verification report](../../artifacts/research/reviewer_round2_experiment_d_stage1_training_remote_verification_v1.json) directly lists all 25 selected checkpoint path/SHA256/size descriptors and all five frozen original references, preserving the unmodified event schema. Every selected payload was rehashed during the barrier report audit. The registry contains complete provenance for exactly 25 scientific fits and five original references; validation passed.

The [training completion report](reviewer-round2-experiment-d-stage1-training-completion-v1.md) records all 25 statuses, epochs, checkpoint SHA256 values, recorded training/outer wall times, matched initializations, augmentation checks and operational disclosure. Its pre-publication PENDING status is a historical snapshot, resolved by this separate report and event 472; it was not rewritten. The [retention inventory](../../artifacts/research/reviewer_round2_experiment_d_stage1_training_checkpoint_inventory_v1.json) binds all 191 retained local checkpoint files (8,737,816,207 bytes) plus the unchanged original references. Large checkpoint payloads were not added to Git; off-host backup remains NOT VERIFIED.

The registry commit added exactly 1,859 intended small provenance files, with no modification of prior files or inclusion of unrelated local files. This report and event 472 are archived in a separate metadata-only commit. To avoid a circular commit assertion, that archival commit is not self-embedded here; its identity is available through this file's Git history. Final live HEAD and exact registry bytes are checked after its push and reported to the author.

Source 14128 remains RECOVERED_GENERATED_OUTER_LIFECYCLE_UNKNOWN; original exit and reap remain UNKNOWN_NOT_DURABLY_RECORDED. No historical output or missing lifecycle evidence was reconstructed.

Starting free disk: 309,732,673,847,296 bytes. Final barrier-audit free disk: 309,371,493,941,248 bytes, measured 2026-10-05T15:24:12.831510+00:00. These are shared-filesystem readings, not job-local consumption. GPU: NVIDIA H100 NVL MIG 3g.47gb; peak GPU memory was not measured.

Counts: assigned 25; ordinary completed 25; scientific-fit technical failures 0; retries 0; replacements 0; extra fits 0. One separately disclosed inline-controller error occurred before any fit-2 claim or launch; it did not cause a scientific retry.

Zero final-test source attempts, final-test inference, D2 scientific closed-loop episodes, D1/D2 scientific effect analyses, D3 projections, or manuscript changes. No annotation export, contrast inference, Experiment C, or second-task execution. The final ledger audit has 472 events, no active assignment, and no later-stage state.

**STOP for author review after archival push and final live-remote verification.** This registry and report confer no additional collection, inference, or analysis authority.
