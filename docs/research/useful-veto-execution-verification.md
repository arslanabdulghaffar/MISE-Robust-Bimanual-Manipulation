# Useful-veto execution verification before study collection

Date: 2026-09-30. Scientific basis: unchanged `a5ead0b` commissioning protocol. Completed image-only prerequisite milestone: `970e611`.

## Scope

Only author-approved Experiment A is executable. No Experiments B/C, model/kernel tuning, source replacement or amendment to previous research artifacts is allowed. The new final protocol must be committed and pushed before constructing study seed 11001. The training/preflight sources remain those committed before fitting at `3ec4bc4`.

## Verification performed

`python3 -m unittest discover -s tests -p 'test_*useful_veto*.py'` passed **169 tests** after the final cleanup-guard change (5.465 seconds). These are synthetic/static/mocked contract tests, not new robot experiments or study-model predictions. The intentionally failing mock preflight fixtures printed STOP messages while their tests passed. A preliminary attempt to use pytest found it unavailable; the repository's unittest tests were then run directly without package installation.

The new execution adapter was independently reviewed for exact boundary accounting, source-cluster resampling, boundary-first aggregation, fixed five-model panels, missing predictions, missing continuation outcomes, and degenerate/undefined interval handling. Synthetic fast sufficient-statistic calculations match the existing frozen analysis formulas. All 10,000 bootstrap draws retain both boundaries, assignments and model panels together; they never treat model predictions as independent environments.

The study-seed adapter preserves the commissioned constructor, controller, evaluator, action application and snapshot machinery, changing only the authorized seed scope and study episode identifier. It requires committed protocol/source bytes and live private `research/main` equal to local HEAD. The scene's mesh bytes are bound separately to the committed submodule gitlink and historical mesh blobs; they are not incorrectly treated as main-repository blobs. Each restoration rechecks immutable authorization and exact snapshot/hash/version/RNG/alias contracts without stepping or forwarding physics.

The new collector exclusively creates state records and native RGB before downstream continuation. It retains all 200 assigned accounting slots, including unreached and failed generation states. Integrity failures stop globally. Review identified a cleanup path that could skip clone cleanup or misclassify a cleanup exception; this was corrected **before final protocol creation or any study environment**. Clone and source cleanup now execute unconditionally, failures stop globally, and original error chains are preserved. Mock tests cover generation, continuation and nested cleanup failures.

The inference adapter requires sealed physical data and blinded annotations before loading models. It checks the exact successful numerical preflight environment, hashes all ten checkpoints, uses only native RGB plus canonical text where applicable, and journals each returned prediction with flush/fsync before the next call. Partial failures are preserved and cannot silently restart. Latencies are synchronized runtime-call measurements, including preprocessing and any runtime authorization checks, not isolated GPU-forward benchmarks.

The final-protocol builder was independently reviewed; its 19 pure tests passed. It verifies the sealed five-fit panel, recomputes held-out metrics from saved predictions, retains v1 scientific predicates/kernels/statistics, discovers local Python dependencies without importing models, binds scene/configuration/mesh provenance, and exclusively creates a new YAML. Creation alone does not bypass the independent commit/push execution guard.

## Preservation / limitations

Before this freeze, `git diff a5ead0b --name-status --diff-filter=MD` was empty: no pre-existing tracked file was modified or deleted. New files only were added. Six unrelated local files remain outside staging and were not opened or hashed.

These checks establish implementation and provenance prerequisites, not favorable scientific results. Native-image observability will be annotated blind to assignment, privileged truth, model predictions and downstream outcomes. The annotation is AI-assisted, not a human inter-rater reliability study. All future results must retain the distinction between visible drawer loss and partially visible/occluded retention loss, with no hidden-history reasoning claim inferred from a correct model rejection.
