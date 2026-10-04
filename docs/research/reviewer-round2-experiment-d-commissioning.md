# Experiment D: non-study commissioning

## Scope

Handoff status: **BLOCKED_COMMISSIONING_NOT_EXECUTION_READY**. Collection passed; model commissioning failed before any fit or inference on a relative-output-path bug. The failure is preserved in `model_commissioning_failure_v1.json`. D2 commissioning was not started, no repair/retry was performed, and no READY V1 protocol is claimed. The model and D2 commands below document the attempted/planned workflow, not permission to resume it.

The approved baseline is `0fe3dedf446e3175a6bf484730be5427989383be`. The author approval is transcribed in `reviewer-round2-experiment-d-implementation-authority.txt`. This record concerns operational implementation checks only. No scientific D1/D2 population, model fit, boundary prediction, task-success comparison or operational-effect analysis is commissioned here. Historical A/B evidence, scientific models and paper claims are not changed.

The five scientific authorization flags remain false in every commissioning authority. A separate `commissioning_authorized: true` field permits only the named operational stages and reserved non-study identities. Collection workers, GPU model commissioning and D2 workers run serially without overlap. Each stage has a new immutable authority; earlier commissioning freezes are not rewritten to accommodate later code.

## Identity and source provenance

The refreshed seed audit and reservation are:

- `artifacts/research/reviewer_round2_experiment_d_preexecution_seed_audit.json`
- `eval/research/reviewer_round2_d_nonstudy_seed_reservation.json`

The current approved tree and reachable Git history were audited before any worker was started. The scientific source ranges 14001–14200 and 15001–15050 were excluded from commissioning, including their unassigned capacity. Collection uses 1000001–1000012, D2 uses 1000013–1000018, and generated RGB fixtures use 1000019–1000022. Fitting seed 42 in a synthetic smoke fit is a model initialization identity, not an environment/source identity.

Each physical parent makes an exclusive canonical claim, launches one fresh child, waits at most 900 wall-clock seconds, and reaps it. Successful publication requires environment closure first, a bound result and completion record second, and a verified normal parent exit last. A timeout is technical missingness, not physical failure; it is preserved and stops commissioning. There are no replacement identities or alternate-output retries.

Frozen authorities bind the new stage's implementation, the reused historical mechanics, scene assets, package versions and refreshed seed audit. The final V1 protocol additionally binds all D components, tests and commissioning reports together. Hash validation precedes guarded native/model imports.

## Collection commissioning

Command:

```sh
PYTHONPATH=src:scripts python3 -B scripts/commission_reviewer_round2_d_physics.py --stage collection --protocol eval/research/reviewer_round2_d_collection_commissioning_v1.yaml
```

The 12 source identities are assigned before execution. The first ten use the production 7,500-control-step source budget. The last two use a deliberately zero source budget solely to commission explicit `BOUNDARY_UNREACHED` accounting; this is a non-study synthetic control-flow test, not a proposed scientific budget change. Training/validation/final-test role labels cycle to exercise both continuation-ineligible and continuation-eligible paths.

Every reached B3/B5 source is saved as a trusted complete snapshot. Independently restored sham/disturbance descendants must match its recorded controller/evaluator/physics/RNG state and native RGB before intervention. The collector calls the immutable A intervention and scorer; assignment is never a validity label. Actual action/force vectors are recorded and checked on every tick. B3 uses −1 N for 30 ticks plus 15 zero-force settling ticks versus 45 zero-force sham ticks. B5 sets actuator 11 to absolute +0.22 rad throughout all 15 ticks, versus the original saved vector for the same sham duration. Branch start/end clocks must match; there is no teleportation, timer/budget reset or certificate edit.

The designated non-study final-test source 1000003 additionally duplicates each generated post-intervention schedule-only continuation from the same complete state. The immutable comparison checks every recorded action, integration state, clock, controller/evaluator state, authorization-boundary trace and terminal record. The final proof records the scope of this finite operational test; it is not a claim of global simulator determinism or equivalence to a repeatedly gated learned policy.

Operational result: **12/12 PASS**, 825.921 s aggregate wall time. All 48 assigned branch slots are accounted: 40 generated and eight deliberately unreached. Forty restore/native-RGB/per-tick intervention checks passed, as did four twin-continuation comparisons. Twelve schedule continuation traces were recorded and 56 sessions closed. These are operational accounting counts, not physical-validity or task-success rates.

## Model-path commissioning

Command after all collection workers have exited:

```sh
PYTHONPATH=src:scripts python3 -B scripts/commission_reviewer_round2_d_models.py --protocol eval/research/reviewer_round2_d_models_commissioning_v1.yaml --output artifacts/research/reviewer_round2_d_commissioning_v1/training_smoke --pretrained-weights /root/.cache/torch/hub/checkpoints/resnet18-f37072fd.pth --device cuda
```

Input pixels are seeded generated random RGB fixtures, not simulated robot states, historical images or D scientific observations. For all five fitting seeds, actual initialized P0/P1/V0/V1 networks must have byte-identical corresponding shared tensors; heads must match within the progress family and within the validity family. The two families retain their required seven-versus-two output difference.

Five tiny seed-42 fits exercise P0, P1, V0, V1 and the D2 augmented seven-class path for their fixed 12 epochs. These are not any of the 25 future scientific fits. Clean validation exercises each registered checkpoint-selection rule; saved checkpoints are loaded through the inference path and each processes the fixed five-factor contrast grid on the eight synthetic boundary fixtures. Synthetic losses, predictions and selected epochs are operational trace data only and do not estimate robotics accuracy or justify a hyperparameter choice.

Pure tests separately check the exact augmentation-key construction and common P1/V1 and D2 command-variant draws. The live commissioning run checks real tensor initialization, save/load compatibility, output schemas and the CUDA runtime. The ImageNet initialization file is local and hash-verified; it is not downloaded or changed.

Operational result: **FAILED BEFORE FIT/INFERENCE**. The CLI passed a relative `--output` to fixture creation; its first PNG path then failed `path.relative_to(absolute ROOT)`. Exit code was 1. The exact command, traceback, source/protocol hashes and one preserved PNG are in `model_commissioning_failure_v1.json`. Zero fits and zero inference calls ran. The five-seed initialization loop was reached before the failure, but its report was not published; therefore shared initialization is **NOT_DURABLY_ATTESTED**, not a commissioning PASS. Failed-attempt elapsed time was not durably recorded. No source repair, second attempt or output overwrite followed.

## D2 commissioning

Command after model commissioning has passed:

```sh
PYTHONPATH=src:scripts python3 -B scripts/commission_reviewer_round2_d_physics.py --stage d2 --protocol eval/research/reviewer_round2_d2_commissioning_v1.yaml
```

Six fresh workers cover original seed-42 checkpoint × contrasts 1.0/0.5/0.25 and synthetic commissioning augmented checkpoint × the same factors. They use six distinct reserved non-study environment identities. This small unmatched operational set must not be analyzed as an augmentation effect. The augmented fixture checkpoint cannot be substituted for a scientific checkpoint: scientific authority requires the committed complete 25-fit selection registry and `purpose: SCIENTIFIC` provenance.

The runner uses the frozen deployed contrast executor. Gate transformations operate on copies of native RGB, while controller RGB remains unchanged; raw-input and memory-isolation checks must pass. Normal exit, cleanup and exact output/protocol/checkpoint bindings are verified. No success-rate comparison is reported.

Operational result: **NOT STARTED**, because the augmented commissioning checkpoint does not exist. No D2 commissioning result or controller-RGB isolation PASS is claimed.

## Pure tests and immutable log transcription

The registered test supervisor is `scripts/test_reviewer_round2_d_preexecution.py`. Each suite runs in a fresh interpreter, so the original design test's import-isolation requirement remains meaningful. Tests use synthetic records, generated fixture files or fake environments; there is no scientific dataset access, network training/inference or native environment construction. Simulator module import in the fake-environment intervention tests is distinct from simulator execution.

Final pure-test report: `pure_tests_final.json`, **169/169 PASS** across nine isolated suites. These tests did not expose the live fixture-exporter path bug; passing unit tests alone does not establish commissioning readiness.

The separate static-audit authority allowed only transcription of an immutable stored log. `static_audit/clean_9001_boundary_audit.json` reproduces the six recorded progress predictions `[1,1,2,3,5,5]`, separating two eligible-phase acceptances from four latest-completed-phase acceptances. The log does not establish instantaneous physical prerequisite truth, which remains `UNKNOWN_NOT_STORED`; recorded task outcomes are not substituted for it. No new model call or scientific outcome analysis was performed.

## Retention, runtime and handoff

All attempts remain under `artifacts/research/reviewer_round2_d_commissioning_v1`. The archival inventory binds 250 payloads, totaling 4,499,593,935 bytes. Its 230 small reports, claims, lifecycle records, native images, generation checks and traces total 57,996,969 bytes and are committed. Twenty trusted snapshots total 4,441,596,966 bytes and remain local with committed hash/size provenance rather than being inserted into Git. No model checkpoint was produced by the failed attempt. This is a committed provenance trail, not a claim that large binary payloads have a verified off-host backup; off-host retrieval remains unverified.

Commissioning runtime and retained-storage totals are operational measurements only. The previous design's scientific runtime estimates remain planning estimates, not results from this smoke population. In particular, early-stop behavior of a fixture-trained checkpoint cannot estimate scientific D2 duration. Scientific D1 loader verification streams all bound source snapshots, potentially roughly 58 GB for a 130-source training/validation seal per fit; its extra I/O was not included in the earlier GPU-only training allowance. Wall-clock and storage capacity must account for that conservative repeated provenance verification.

Measured collection wall time is 825.921 s. Model attempt duration and peak storage/memory were not durably measured. `artifact_inventory.json` records the exact retained byte count and large local-only snapshot payloads; it does not imply verified off-host backup.

Two independent human annotators and a blinded adjudicator are not confirmed. `OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED` remains a scientific-primary blocker. No AI-only annotation is substituted. The immediate operational blocker is the failed model commissioning. The proposed repair is to normalize the fixture output to the already authorized absolute `permit.output`, add a regression test, preserve this failed attempt, then freeze a new source/protocol/attempt if the author approves. No completed collection worker should be rerun. This archival handoff does not enable any scientific execution.
