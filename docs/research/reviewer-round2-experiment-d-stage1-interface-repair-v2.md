# Experiment D Stage 1 authorization-interface repair V2

Status: **STAGE1_INTERFACE_READY_FOR_EXECUTION_REVIEW**. This phase implemented and tested the interface only. Scientific Stage 1 has **not** started. The author must review this package before resuming collection.

## Authority and preservation

The approved starting local and private `research/main` HEAD was `11efa90b98d57268807b8f9e80c52f0d1882589a`. The [repair approval](reviewer-round2-experiment-d-stage1-interface-repair-approval-v2.txt) preserves the author's wording with CRLF-to-LF normalization and a terminal newline. Its original attachment SHA256 is `a24f0faddf0c24e72fc5573063f018458bd8027a9a2b0c9c950f4db818caeabb`. The prior scientific Stage 1 approval and blocked V1 preflight remain unchanged.

The frozen review protocol SHA256 remains `71bcdceb056d7c3f2d835b1acf9a2d2d8d0582d46e92f8eb7a4fc528840222e2`. Its five generic scientific flags remain false. All **217 source bindings and 13 asset hashes** passed, including the old generic authority, collectors/trainers/sealers, A/B implementations and historical failures. No existing tracked file was modified. Six unrelated untracked files were not opened, hashed or staged.

New [Stage 1 authority](../../eval/research/reviewer_round2_experiment_d_execution_stage1_authority_v2.yaml): SHA256 **`f69101fa9f360ecc71764daac64db6c356650e5ae2b6c04e051242770309e420`**. It binds the original review, both author approvals, source freeze, previous verification, historical and refreshed seed evidence, passing tests and all 18 new source/test entrypoints. Its immutable identity governs the later stages; progress belongs exclusively in the append-only ledger.

For compatibility with unchanged scientific records, their legacy `protocol_sha256` field denotes this immutable execution-authority hash. New stage records also bind `review_protocol_sha256` separately. This does not rewrite or authorize the historical review protocol.

## Explicit permission boundary

Allowed operations, each mapped to its own permission and subject to durable ordering/assignment barriers:

```text
D1_TRAIN_COLLECTION
D1_VALIDATION_COLLECTION
TRAIN_VALIDATION_SEAL
D1_TRAINING
D2_AUGMENTED_TRAINING
MODEL_SELECTION_REGISTRY
D1_FINAL_TEST_COLLECTION
D1_FINAL_TEST_SCHEDULE_CONTINUATION
BLIND_ANNOTATION_EXPORT
DATA_SEAL
PROVENANCE_VERIFY
```

Explicitly forbidden operations:

```text
D1_FINAL_TEST_MODEL_INFERENCE
D1_CONTRAST_RESPONSE_INFERENCE
D2_SCIENTIFIC_CLOSED_LOOP
D1_EFFECT_ANALYSIS
D2_EFFECT_ANALYSIS
D3_MODEL_POLICY_PROJECTION
MANUSCRIPT_REVISION
EXPERIMENT_C
SECOND_TASK
```

Unknown operations fail closed. The generic `execution_authorized` flag cannot authorize D2, nor can training authorize inference, registry creation authorize inference/analysis, or export authorize analysis. Blind export explicitly works with `scientific_analysis_authorized: false`. The runtime entrypoints reject commissioning, arbitrary scripts and direct scientific launches without their durable outer coordinator claim. A preclaim check is explicitly not an execution permit.

## Frozen-code interface routing

No existing module globals are monkeypatched and no frozen source file is edited. The new bridge compiles a private module from the exact hash-bound frozen source, replacing only enumerated authority/helper import routes. The collection parent's one worker-entrypoint expression is routed to a new versioned shim so the child cannot accidentally re-enter the old generic authority.

The full AST is reverse-checked against the original for all six registered adapted modules; everything except those explicit interface routes must be identical. Original `__file__` identities are retained for scientific implementation provenance. An import-only integration check loaded the adapters without loading Torch, Torchvision, MuJoCo, VLA or the physical collector. These are narrow structural/interface checks, not a new physics-equivalence experiment or a universal program proof.

Collection authorization/registry integrity checks finish before process-local isolation is installed. Collection then rejects checkpoint opens and learned-model imports. The frozen collector contains no later authority/model calls. Final-test continuation is allowed only inside its active final-test source claim; there is no standalone continuation/replay dispatcher and no learned D gate.

## Machine-enforced stages and provenance

The versioned coordinator launches one explicit assignment at a time; it does not automatically begin a scientific queue. The append-only ledger uses exclusive, fsynced hash-chained event files, fixed identity paths, timestamps, authority/review hashes, input/output bindings, process identities and terminal/reap evidence. Unattempted is never converted to technical missing; failed attempts are preserved and cannot be silently relaunched.

Required order is TRAIN 100 terminal assignments, VALIDATION 30 terminal assignments, train/validation seal, exact commit/push/live-remote seal verification, the fixed 25-fit sequence, complete model registry, exact commit/push/live-remote registry verification, FINAL TEST 50 assignments with once-only continuations, separate observation/outcome seals, blinded export, then STOP.

Before a child can pass its gate, the parent publishes the durable claim and PID/start event, then releases it through an operational pipe. This does not consume scientific RNG. Failures before trainer-plan creation still have outer accounting. Partial epoch/checkpoint files are retained with hashes and explicitly marked unvalidated/incomplete, not promoted to a completed fit. The frozen environment-close-before-completion and parent-reap ordering is preserved.

The train/validation validator checks exact 100/30 assignments, all four branch slots per source, common known-label mask, targets 3 and 5 and both VALID/INVALID classes in each split. Cross-source checks apply within and across splits to native/decoded/resized images, snapshots, trajectories, environment identity and descendants. Every bound PNG, including original source captures, gets a source-owned decoded identity audit; this supplements the new audit without changing the frozen observation manifest. Missing support/collisions stop publication, without replacing sources or editing labels.

The registry contains all 25 fits directly, in seed-major P0/P1/V0/V1 order followed by five D2-augmented fits. Direct fields include corpus seals, architecture, initialization witnesses, augmentation, recipe, complete epoch history, selected epoch/checkpoint, implementation/runtime and terminal status. Selection is verified against the frozen earliest-strict criteria, not recomputed to choose a different checkpoint. All five original D2 references are explicitly bound to their fixed historical hashes. Every runtime training/final-test barrier rechecks exact committed bytes and live private `research/main`; stored branch names or old remote assertions are insufficient.

## Observation, outcome and annotation isolation

The final observation seal remains separate from the continuation-outcome seal. Initial DATA_SEAL acceptance reconstructs the outcome seal from its exact saved branch records and publishes an integrity receipt. Later ledger replay verifies that receipt without opening or hashing outcome-seal/payload bytes. Thus export authorization does not consume continuation outcomes indirectly.

The new exporter reads only the bound final observation seal/audit/manifest and native PNGs for package construction. It rejects outcome/model input paths and fields. Two domain-separated keyed orderings produce independent public annotator manifests; public rows contain only opaque identity, native image location and frozen boundary wording. Blank templates/rubric accompany them. Native pixels are not altered; metadata-bearing PNGs are rejected. The separate private directory is mode 0700 with 0600 mapping/provenance files. Only public subdirectories are suitable for delivery to annotators; do not distribute the repository, ledger or private directory.

No annotator names or responses are invented. **OBSERVABILITY_PRIMARY_STAFFING_UNRESOLVED** remains in force. Package generation does not resolve the human-dependent scientific primary endpoint.

## Verification results

The new [test report](../../artifacts/research/reviewer_round2_experiment_d_stage1_pure_tests_v2.json) records **508/508 PASS across 21 suites**:

| Suite group | Tests | Result |
|---|---:|---|
| All 16 unchanged prior pure/static suites | 300 | PASS |
| Explicit authority, routing and isolation | 44 | PASS |
| Ordering, lifecycle, remote and ledger barriers | 66 | PASS |
| Cross-source seals and complete registry | 44 | PASS |
| Blinded export and observation-only input chain | 39 | PASS |
| Preflight population and runtime-claim checks | 15 | PASS |

The tests cover the requested A–M denials, premature validation/sealing/training/final-test/export, incomplete registries or missing original references, outcome access, and a complete synthetic stage sequence. Remote unit-test successes are explicitly mocked only in tests; production remote verification has no fake-success option. Fixtures are temporary/in-memory metadata or synthetic images/bytes, never scientific simulator states, trained checkpoints or study outcomes. No commissioning was rerun.

The [seed preflight](../../artifacts/research/reviewer_round2_experiment_d_stage1_seed_preflight_v2.json) passes with no collision indication in the retained evidence: unchanged full V3 historical audit plus the exact 23-addition/two-commit delta to `11efa90`, explicit nested split/capacity validation, and the 18 new interface specification hashes. This is a hash-bound delta refresh, not a claim that the original full-history scanner was rerun or that undocumented external runs can be excluded. D1 remains 180 fixed assignments (100/30/50), D2 remains 30; unused capacities are not replacements.

The [final preflight](../../artifacts/research/reviewer_round2_experiment_d_stage1_preflight_v2.json) reports **STAGE1_INTERFACE_READY_FOR_EXECUTION_REVIEW**:

- Repository available storage: **309,488,733,126,656 bytes**; above the 110 GB high estimate + 110 GB recovery allowance + 25 GB headroom plan. This is observed shared-filesystem capacity, not a quota reservation.
- GPU: **NVIDIA H100 NVL MIG 3g.47gb**, **49,480,335,360 free bytes** of 49,794,777,088 total. Only CUDA identity/memory was queried; no model was instantiated.
- Container memory: limit **53,687,091,200 bytes**, observed use **13,648,449,536**, headroom **40,038,641,664**.
- No stale task-owned worker; all three scientific namespaces absent, including dangling symlinks. No stage ledger or execution claim exists.
- Backup: **OFFHOST_BACKUP_NOT_VERIFIED**. No independent backup destination is asserted. Future local payloads must be retained append-only with committed hash/size manifests; resources must be rechecked before execution.

The final publication check resolves the authority's exact introducing commit and verifies live `research/main` plus all committed bindings after commit/push. It avoids a fabricated self-referential commit SHA inside the file being committed.

## Stop boundary

Scientific sources attempted **0**; scientific fits started **0**; scientific inference calls **0**; D2 scientific episodes **0**; D3 projections **0**; scientific effect analyses **0**; manuscript changes **0**. Scientific environments/states/images/labels/checkpoints created **0**. No final-test population, corpus, model registry or human annotation package was generated in this repair phase.

Stop for author review before scientific Stage 1 resumes. No authority flag or successful pure test in this package is treated as an instruction to start the scientific run during this repair turn.
