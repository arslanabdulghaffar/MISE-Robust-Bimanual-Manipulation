# Experiment D final infrastructure readiness v1

Status: **NO-GO for D1 scientific inference and D2 scientific execution.** This is a preparation report, not execution authority. No scientific inference, simulation episode, training, replacement, retry, or effect analysis was performed for this audit.

## Verified scientific baseline

The independently verified scientific annotation freeze remains unchanged. Its manifest is `artifacts/research/reviewer_round2_experiment_d_v1/annotation_freeze_v1/annotation_freeze.json`, SHA-256 `86b3cb5d5205b55b43f2e2b7d2c22527c9296d6298bcaf61c5a87ba661a4e9fe`. The independent verification receipt is `artifacts/research/reviewer_round2_experiment_d_v1/annotation_freeze_verification_v1/verification.json`, SHA-256 `a9f537a9a0a8560482cf3e815115da2423bffca52e389a28613cbd913ce71862`.

The preservation check passed for all 491 archived files, their frozen permissions and complete path inventory, all three original completed submissions, and 157 references in four earlier evidence manifests (651 unique files hashed). It did not parse answers or recompute agreement. The three agreed B5 undetermined judgments remain preserved. A verified freeze does not mean every judgment is determined: B3 has 100 complete assigned observations, B5 has 97 complete and three undetermined. D1 still proposes inference on all 200 assigned observations; neither their uncertainty nor the registered population is edited. Final endpoint eligibility remains subject to the registered later analysis and is not inferred from infrastructure checks.

The original protocol, historical collection authorities, source freeze, model registry, original submissions, adjudication, and earlier evidence are preserved. New preparation files and adapters are additive. Neither earlier collection authority nor the abandoned early/parallel D2 proposal grants the new operations.

## Backup destination and restoration

The read-only audit inspected all 309 visible mounts and 20 block-device entries. No approved independent private backup destination was found. The large shared Ceph free-space figure is not a dedicated quota or separate failure domain. The roughly 1.1 TB container overlay is not accepted as persistent independent backup. Visible host NVMe metadata does not provide an accessible spare mounted volume. No configured backup service or connected storage plugin established a usable destination.

Preferred arrangement: institution-controlled off-host storage with **at least 1,000,000,000,000 usable bytes**, client-side encryption, restricted authorized access, independent recovery-key custody, and versioned retention with deletion protection. A separate persistent volume can be considered only after its actual quota, ownership, encryption, durability, and failure separation are verified. The retained planning lower bound is **389,437,548,838 bytes**, before subsequent growth; it includes two generations plus 25% margin and does not assume compression or deduplication savings. It is a planning calculation, not a measured current backup size.

Before any transfer, record the concrete endpoint/path, custodian, ACL, available quota, key custody, retention and transfer costs/limits, then obtain the author's explicit approval of that destination and scope. Historical annotation-time custody requirements remain preserved; their application to post-freeze custody must be recorded explicitly rather than silently waived. No private research data has been copied or uploaded during this mission.

The proposed scope includes retained research data/models, source and Git history, every scientific freeze and verification archive, original annotation provenance, complete original and third-researcher UI workspaces under separately restricted access, and the pinned scientific runtime. The unclassified `p3_llama_result.tar.gz` archive is included by default; excluding it requires an explicit scope decision. Credential material used for GitHub login and backup recovery keys is excluded from the research archive and retained through separate secure custody.

Use verified full-history Git bundles for both the reviewed main-repository source commit and the frozen `vendor/SO-ARM100` submodule. Later authority/readiness records cannot recursively include their own backup hashes in that same commit or inventory. Record the pre-execution cutoff and exact control-file exclusions; bind the subsequent approved controls by hash and verify them at the live private tip. These narrow exclusions cannot omit earlier scientific evidence, original answer files, or existing results. Nested private workspaces must belong to their dedicated backup roots without duplicating their credentials into the general research archive. Future assigned outputs are governed by their own exclusive output scope and subsequent backup policy.

After destination approval:

1. Coordinate a consistent snapshot of the completed annotation workspaces; preserve original ownership, modes, answers, receipts and bindings. Any service quiescence must be confined to this approved snapshot window.
2. Record a private complete inventory with file types, paths, byte sizes, SHA-256 hashes, modes, ownership and relevant link metadata. Measure scope growth and reserve both destination quota and an empty private restoration directory.
3. Transfer an encrypted snapshot and retain its immutable snapshot identifier, exact inventory and source-before/source-after checks.
4. Read and verify all stored backup data. If restic is selected, use its full `check --read-data`, rather than treating a metadata-only check as payload verification. [Official restic repository checks](https://restic.readthedocs.io/en/stable/045_working_with_repos.html)
5. Restore the approved snapshot from the backup into the new private directory. Never restore over the research originals. Compare every restored scientific file's SHA-256 and size, inventory completeness, permissions, owner/link handling and the complete 491-file annotation freeze; retain a real restoration receipt. A dry run or a copy from the original source does not satisfy this requirement. [Official restic restoration behavior](https://restic.readthedocs.io/en/stable/050_restore.html)

Backup creation and genuine restoration verification remain **PENDING**, because the destination and transfer approval are absent.

## Private GitHub authentication and committed evidence

The expected research remote is `https://github.com/arslanabdulghaffar/MISE-Robust-Bimanual-Manipulation.git`; the required live ref is `refs/heads/main`. Local branch `research-paper` is at `c7afc27b8c5651ac149a0a45482b01ff37628179`. A fresh noninteractive `git ls-remote` failed with exit 128 because authentication is unavailable. The live private branch and visibility therefore remain unverified. The public origin is not an alternative destination.

The local committed-evidence audit inspected 233 selected paths: 177 match HEAD, 43 are untracked, 12 ignored, and one tracked file is modified. The original protocol, stage-1 and final-test authorities, source freeze and model registry match their committed bytes. At the initial audit, the current annotation-freeze readiness binding and freeze report were not yet committed, and the active HEAD had no current freeze-hash reference. A separate local review ref, `reviewer-round2-infrastructure-preparation-v1`, packages the reviewed 53-path preparation scope: code, tests, documentation, configuration, safe provenance references and exactly two synthetic qualification receipts. The private answer/image/checkpoint payloads and private backup inventories are excluded. The accompanying `local_review_commit.json` records the concrete commit and verifies all committed bytes against the reviewed plan. A separate temporary Git index preserves the active branch, original index and working files. This local review commit is not pushed and does not establish live private evidence.

A separate GitHub CLI 2.102.0 was installed at `/root/project/.mise-infra-tools-v1/gh`. Its official HTTPS release API digest and checksum listing match the downloaded archive; the installed binary is hash-bound in `github_cli_install.json`. System Python, research runtime, Git remotes and global Git configuration were not changed.

The author should run this command in their **private VS Code/SSH terminal inside the research environment**:

```bash
python /root/project/.mise-infra-tools-v1/github-private-login.py
```

Complete the browser authorization with an account that can access the private research repository, including organization SSO if requested. Do not send device codes, tokens, passwords, or terminal screenshots in chat. The helper requires an interactive terminal, verifies the CLI binary and RAM-backed authentication directory, and performs read-only private-repository/ref verification. It does not push files or enable science.

The CLI's browser flow normally uses a credential store and may otherwise fall back to a configuration file. This helper restricts that configuration to owner-only `/dev/shm/mise-github-auth-v1` on verified tmpfs, rather than putting fallback credentials in the project. Temporary authentication may need repeating after the environment restarts. [Official GitHub login behavior](https://cli.github.com/manual/gh_auth_login), [configuration-directory control](https://cli.github.com/manual/gh_help_environment)

After successful authentication, verify the live private tip and exact committed scientific bindings. Review the prepared local commit against the live branch, resolve its private publication scope and integrate only the reviewed preparation. The live private tip must contain the exact reviewed source and scientific bindings before execution admission can pass.

## Runtime and resources

The isolated scientific runtime passed exact version, dependency-lock and native-library integrity checks: Python 3.12.3; PyTorch 2.14.0+cu130; torchvision 0.29.0+cu130; NumPy 2.4.4; Pillow 12.2.0; PyYAML 6.0.3; MuJoCo 3.13.0; CUDA 13.0; OSMesa/Mesa 20.3.5 with LLVM 11.0.1. All 39 pinned distributions and pip 24.0 match, and `pip check` passes. Five native archives and ten installed native members match their recorded source bytes.

An empty 16×16 OSMesa context successfully cleared, read back and closed. CUDA metadata confirms native BF16 support on H100 NVL MIG 3g.47gb, with 49,480,335,360 bytes free at observation. The container has an 8-CPU quota and a 49,999,998,976-byte memory limit. GPU-wide process/usage visibility is restricted; CUDA-visible free memory is availability, not an exclusive reservation. Ceph exposes about 307 TB shared free space, but inherited quota and a reserved output allocation remain unverified.

All **30 unique selected checkpoint files** matched their recorded hashes, including D2's exact ten-model subset. All **217 frozen source/metadata bindings and 13 assets** matched. No checkpoint was deserialized, no image/model inference was performed, and no MuJoCo scientific scene or step was run. These checks establish environment availability and byte integrity; they do not claim a measured scientific execution duration or numerical-equivalence experiment.

Before execution, bind a real allocation/reservation covering the intended run, verify usable output storage and memory on that allocation, and repeat the admission-time resource checks. Shared free space and currently idle GPU memory alone cannot satisfy these requirements.

## Execution guards and non-scientific validation

The final guard and worker qualification passed **59 synthetic tests in 11.007 seconds**, with zero failures, errors or skips. Coverage includes actual backup-scope and restored-permission bindings, source/model qualification bindings, cgroup resource limits, reservation expiry, synthetic D2 adapter arguments for all three contrasts, a complete 900-entry durable metadata chain, tamper detection, child-process cleanup, and failure/timeout/interruption markers that prevent a successful final seal. Independent source review records no open material findings. Both actual command-line entrypoints also denied admission when their separate approved authorities were absent, without creating authority documents or scientific output roots.

These are source review and synthetic qualification results. They do not claim that real model inference or closed-loop execution has been tested. D1 retains the frozen scientific implementation in an isolated namespace with only authority/provenance and output-publication adapters; D2 reuses the frozen executor and controller. No historical scientific source was edited. A real run remains guarded by the fresh backup/restoration, live private Git, resource and operation-specific approval checks.

The new admission checks add unmeasured I/O overhead: D1 retains repeated frozen snapshot checks for each model, and full D2 prefix validation can revisit approximately 809,100 prior-worker entries across parent/child checks. Resource reservations must allow these costs as well as scientific execution. The current evidence does not justify calling the historical expected duration a guaranteed completion window.

## Separate proposed scientific operations

The separate D1 and D2 approval packages are preparation only. Their execution permissions remain false and their author decisions pending. Reviewed adapter qualification is hash-bound. Actual backup/restoration, live committed private evidence and resource reservation must also be verified and bound before a separate executable authority can be created. An explicit approval for one operation never approves the other. Their paths are `eval/research/reviewer_round2_d1_infrastructure_approval_package_v1.json` and `eval/research/reviewer_round2_d2_infrastructure_approval_package_v1.json`; neither is an execution authority.

**D1:** 50 existing source seeds 14131–14180 × boundaries B3/B5 × sham/disturbance = 200 existing observations. Evaluate 30 frozen models (P0/P1/V0/V1 plus original and D2-augmented reference families, across fit seeds 42, 123, 2026, 3407, 7777) at contrasts 1.0, 0.8, 0.5, 0.375, 0.25: **30,000 prediction records**, 1,000 per model. Preserve the original record order and registered native-RGB/canonical-text preprocessing and BF16 readout. No optional image-only models, new episodes, selection, retraining, or effect analysis. Matrix SHA-256: `6fabb5227c72aa4eacd5b3f997548ffc353a1755384d7415e5f8f9eed086accb`.

**D2:** environment seeds 15001–15030 × the same five fit seeds × original/augmented panels × contrasts 1.0, 0.5, 0.25: **900 closed-loop episodes**, using the ten selected checkpoints. Run one worker at a time in environment, fit, panel, contrast order; preserve the 7,500-control-step budget and 900-second worker deadline. Existing controller RGB, physical graph, evaluator, recovery and success semantics remain unchanged. Stop on technical/integrity failure; no automatic retries, replacement seeds, resume, overwrites or effect analysis. Seeds 15031–15050 remain unused. Matrix SHA-256: `bd3ace3aee197e5fa0ca413bde2f543faab4d3785d25f4fd781f4e707a0663d5`.

The frozen protocol's sequential planning estimates are D2 **8.37 hours expected**, with **5.20/33.67 hours low/high scenarios**, and boundary inference **0.40 hours**, with **0.10/1.00 hours low/high allowances**. These are historical planning estimates, not timings measured by this mission; the boundary allowance also contemplated optional diagnostics that remain excluded here. Additional admission, hashing, loading, logging, transfer and contention time is unmeasured. D2's 900 × 900 seconds = **225 hours** sums the worker watchdog budgets; it is neither an expected runtime nor a guaranteed overall wall-time bound. No scientific benchmark was run to refine these figures.

## Required decisions and current conclusion

The next author action is to provide a concrete private backup destination and custodian and complete the private-terminal GitHub authorization. After destination verification, explicit approval is required before any research transfer. A successful real backup/restoration, committed live private evidence and a resource reservation must then pass. Finally, obtain separate, exact D1 and D2 author decisions binding their respective finalized payload hashes; no historical authority is edited or reused to imply approval.

**Experiment D is not yet scientifically execution-ready.** Annotation freeze and runtime/model integrity have passed; backup/restoration, authenticated live committed evidence, reserved resources and separate author approvals remain unresolved. The additive adapters passed independent source review and 59 synthetic tests. Exact qualification, preservation, source, runtime and pending-approval bindings are recorded in the accompanying infrastructure evidence; they grant no scientific authority.

Private evidence directory: `artifacts/research/reviewer_round2_final_infrastructure_readiness_v1/`. Its final inventory records exact per-file hashes. This report does not override any execution guard.
