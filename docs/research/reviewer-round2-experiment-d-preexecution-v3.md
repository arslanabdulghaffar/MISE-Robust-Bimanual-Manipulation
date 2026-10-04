# Experiment D — metadata-only provenance finalization V3

## Authority and preservation

This phase starts from verified private `research/main` commit `4ba2a2ab6e75afa82e33a7a5b138693d2d3746e8`. The author approval is archived in `reviewer-round2-experiment-d-provenance-authority-v3.txt`. Only a new versioned static checker, pure regressions, seed/provenance metadata and a conditional review-only protocol are authorized. No existing tracked file is to be modified.

The original checker and frozen authorizer remain unchanged, as do the failed V1 model attempt, failed V2 provenance-preparation record, successful V2 model and D2 commissioning, accepted collection, and all historical A/B evidence. The earlier checker attempt remains failed; the new proof must not relabel it. The preservation audit rehashed all 447 previously inventoried payloads (6,250,563,227 bytes), 208 source bindings and 13 asset bindings. B5 remains the absolute `action[11] = 0.22` target held for all 15 ticks (6 + 9); it is not an additive offset. `mise-D-photo-v1` remains unchanged.

## Narrow checker repair

The new `scripts/prepare_reviewer_round2_d_provenance_v2.py` recognizes only the already-existing `self.env.render("top").tobytes()` chain when used directly in the audited native-RGB digest assignment inside `Session.authorize`. Recognition is structural AST validation, not substring matching or a general `.tobytes()` permission. The actual immutable source and malformed/learned/future-state variants are covered by new pure regressions. The original checker and tests are retained unchanged.

The final test supervisor is a new versioned file, `scripts/test_reviewer_round2_d_preexecution_v3.py`; it includes all thirteen prior suites plus the new checker, seed-audit and reconciliation suites. No accepted commissioning execution is repeated by these tests.

## Evidence interpretation and review gate

The trajectory/no-later-model artifact reuses the four saved non-study twin-continuation comparisons and a static audit of the exact frozen source. It is metadata provenance, not a new trajectory, model inference, scientific outcome analysis, universal determinism proof or claim of robotic safety.

All accepted commissioning keeps its original authority/test/audit bindings. The new tests, seed audit, proof, source freeze and inventory are additional provenance; they do not retrospectively rewrite the earlier authorities. The new seed audit explicitly recognizes the 12 used collection identities, six used D2 identities and four generated-image fixture identities, while scientific reservations remain unused.

The final protocol cannot literally embed the SHA of the commit that contains those same bytes. Its Git binding therefore names the approved baseline and exact source/artifact hashes, requires the unique introducing commit containing the exact protocol/verification bytes, and requires that commit to match private `research/main` on publication. The final commit SHA is resolved and reported after commit/push, rather than fabricated inside a self-referential file. This is a publication-identity check, not future execution authority.

Human staffing remains `OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED`. Implementation/operational readiness is distinct from observability-dependent primary scientific readiness. A later author decision may separately authorize collection/training; the observability-dependent final primary cannot be claimed complete without the required independent human annotation and blinded adjudication process. No annotators are invented and no AI-only substitute is used.

## Unchanged future scientific design

D1 assigns 180 source clusters: training 14001–14100 (100), validation 14101–14130 (30), and final test 14131–14180 (50). Capacity 14181–14200 is unused, not replacement allocation. P0/P1/V0/V1 each use fitting seeds 42, 123, 2026, 3407 and 7777: 20 planned D1 fits. Five augmented D2 fits bring the future scientific total to 25; none of those fits ran in this metadata phase.

D2 assigns 30 independent matched environments, 15001–15030, across five fitting seeds, two panels and three contrasts (1.0, 0.5, 0.25), totaling 900 planned episodes. Capacity 15031–15050 is unused and is not a replacement pool. Original nonaugmented models are not refitted.

The D1 primary remains the fixed-five-fit mean clean-image B3 visible-pair balanced-monitoring-accuracy difference V0 minus P0. Eligibility requires a valid sham and isolated, current-image-observable drawer-loss invalidity. The primary requires complete accounting for all 50 assigned B3 sources and at least 30 qualifying pairs; missing/unreached B3 records do not permit an available-case redefinition. B5 is secondary and separately stratified by observability. Source-cluster bootstrap, joint descendants, unknown-outcome withholding and no-replacement rules remain unchanged.

Augmentation remains probability 0.8, brightness U[0.8,1.2], contrast U[0.7,1.3], saturation U[0.8,1.2], with all three PIL operators in random order before resize/normalization. D3 remains a one-shot, descriptive operational-consequence projection from once-only scheduled continuations, not additional executed learned-gate rollouts or a safety-benefit claim. The new proof does not turn these planned scientific analyses into completed results.

## Final recorded outcome

**PASS — prepared for final author execution review, not scientific execution.**

- Pure/static tests: **300/300 PASS** across 16 suites: all 223 prior tests unchanged, 26 new checker tests, 19 new seed-audit tests and 32 new reconciliation tests. The actual immutable authorizer passes the new checker; the original checker still fails exactly as preserved.
- Metadata proof: `recovery_v2/trajectory_equivalence_v3.json` passed. It binds the authorizer, new and old checker, test report, source freeze, collection/model/D2 reports, seed audit, preservation report and relevant configuration/assets. Final verification reconstructed the entire proof from the actual immutable source and four saved comparisons and required exact equality. No runtime evidence was fabricated or recollected.
- Accepted commissioning reused unchanged: 12/12 collection workers, five synthetic model fits and 200 inference calls, all-five-seed initialization attestations and live augmentation witnesses, and 6/6 D2 workers with RGB isolation. **None was rerun in this phase.**
- Refreshed seed audit: **PASS** across 103 reachable commits, 8,297 unique historical text/configuration blobs (564,193,033 bytes), with no collisions, parse errors, unapproved references or scientific outputs. Actual accepted non-study use is reported as used, not falsely marked unused.
- Source freeze: 217 source bindings and 13 asset bindings. No existing tracked file changed; A/B history and both failed attempts remain unchanged. The earlier V1 model initialization remains `NOT_DURABLY_ATTESTED` for that failed attempt.
- Commissioning inventory: 452 payloads, 6,255,385,071 bytes, excluding the inventory's own bytes. All 447 earlier payloads are unchanged. The 58 large checkpoint/snapshot binaries (6,180,012,012 bytes) remain local with committed hash/size bindings, not reloaded or newly trained. Off-host binary backup remains `NOT_VERIFIED`.
- Final protocol: `eval/research/reviewer_round2_experiment_d_protocol_v1.yaml`, status **`READY_FOR_AUTHOR_EXECUTION_REVIEW`**.
- Final file-based verification: `artifacts/research/reviewer_round2_experiment_d_preexecution_verification_v3.json`, status **`PASS`**, binding the exact final protocol SHA256 `71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2`.

### Preserved serialization check

The first protocol candidate was JSON-encoded. Its in-memory contract passed, but the saved-file check correctly rejected it because JSON coerced the integer keys in `d1.validity_labels` to strings. That candidate is retained unchanged as `artifacts/research/reviewer_round2_d_protocol_candidate_rejected_v3.json`; `reviewer_round2_d_protocol_serialization_check_v3.json` records the failed read-back. Its proposed READY status was not accepted by final validation.

The final file was serialized as YAML from the same assembler output, with exact `yaml.safe_load(serialized) == document` validation before saving. Integer label keys 0 and 1 are preserved. Strict scientific-contract comparison and the full file-based verification then passed. This is an encoding correction, not a change to the design, checker, frozen source/test/proof hashes or commissioning. These two diagnostic files sit outside the commissioning inventory and are separately committed as metadata-only publication evidence.

### Exact repair identities and remaining author gates

- Original checker, unchanged: `scripts/prepare_reviewer_round2_d_provenance.py`, SHA256 `4330db1c83779bca73d176858ee2c3a2fac75499f5d0a2d2d4834f97624f4fa5`.
- New checker: `scripts/prepare_reviewer_round2_d_provenance_v2.py`, SHA256 `2491b2d243aa3056681af6cbd089a7fa86abc26d6bf72c43f1c7a861f4782964`.
- Immutable authorizer: `scripts/useful_veto_harness.py`, SHA256 `766fd390bc81c6bad7c48473a87a9bd3a0552d649f5177d5cb5e5a4bec89172e`.

Human staffing remains **`OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED`**. The review-only READY status does not confer collection/training authority and does not satisfy the human-dependent primary-analysis gate. `execution_authorized`, `training_authorized`, `study_collection_authorized`, `model_inference_authorized` and `scientific_analysis_authorized` all remain **false**.

This phase ran CPU/static checks and metadata generation only: no scientific collection, training, inference, D2 execution or D3 outcome analysis, and no commissioning rerun. No MuJoCo environment, scientific state or model was instantiated. Manuscript work, Experiment C and a second task remain outside this approval. Final commit/remote identity is checked after publication with the read-only containing-commit verifier described above, and work stops for author review.
