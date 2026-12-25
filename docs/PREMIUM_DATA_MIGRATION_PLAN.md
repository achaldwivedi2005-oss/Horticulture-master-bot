# Premium Data Migration — Safety Plan

Status: planning only. No production changes are included in this document.

## Non-negotiable safeguards

- Do not delete, overwrite, or rewrite any question-bank data.
- Do not remove or disable any existing bot, Mini App, quiz, test-series, reporting, or admin feature.
- Do not rewrite Git history or force-push as part of this planning stage.
- Do not deploy to production.
- Keep the existing local-file loading path working until a replacement has passed validation.
- Preserve question IDs, test IDs, question order, options, correct-answer indexes, explanations, matching overrides, access tiers, and metadata.

## Backup verification

The private repository `achaldwivedi2005-oss/Horticulture-master-private-data` currently contains the following 20 content/seed files copied from the public repository. Git blob SHA comparisons were checked against the public source for all 20 files and matched:

- `data/icar_phd_jrf_srf/catalog.json`
- `data/icar_phd_jrf_srf/matching_overrides.json`
- 15 ICAR Ph.D. JRF/SRF paper JSON files (2020–2024; Floriculture, Fruit Science, Vegetable Science)
- `data/icar_pyq_seed.json`
- `miniapp_handbook_series.js`
- `jitendra_series_seed.py`

This verifies the current file contents match at the time of comparison. It does not prove ownership or redistribution rights for source-derived questions, PDFs, or other third-party material. Those rights need a separate review.

## Runtime dependency audit

The current application has direct dependencies on these paths/modules:

1. `bot.py` loads the ICAR Ph.D. JRF/SRF catalog, paper JSON files, and matching overrides from `data/icar_phd_jrf_srf/`.
2. `bot.py` imports `seed_jitendra_series` from `jitendra_series_seed.py` and calls it during startup.
3. `bot.py` imports the ICAR JRF seed migration from `data/icar_pyq_seed.json` during database initialization (schema migration version 35).
4. `bot.py` serves `miniapp_handbook_series.js` as the Handbook Mini App asset.
5. `public/icar-pyq.js` is Mini App feature logic and must not be confused with the question-bank JSON data.

Therefore, removing the files from the public repository before replacing these paths would break or change runtime behavior. The UI scripts and data loaders must be treated separately.

## Proposed migration design (not implemented)

### Phase A — Add a data-provider boundary

Introduce a small provider layer for premium content with stable interfaces for:
- ICAR catalog retrieval
- ICAR paper retrieval by existing test ID
- matching-override retrieval
- ICAR seed bundle retrieval
- Handbook/Jitendra series seed payload retrieval

The provider must preserve existing return shapes so current callers and API response contracts do not change. Existing local files remain the fallback during development and rollout.

### Phase B — Private storage and access

Select a private runtime storage method before changing loaders. Candidate: a private object store or authenticated private data endpoint with credentials supplied only through host environment secrets. Do not embed credentials, private URLs with long-lived tokens, or premium content in public source code.

The provider should:
- authenticate server-side only;
- reject missing or invalid credentials clearly;
- validate payload schema and expected identifiers;
- cache verified data in memory or on private persistent storage;
- avoid exposing private storage credentials or raw object URLs to Mini App clients;
- fail closed for premium content rather than silently returning an incomplete paper.

Do not select a storage provider until the owner confirms the available hosting/storage setup and backup/restore requirements.

### Phase C — Compatibility and integrity tests

Before any public data file is removed, add tests that prove:
- every catalog test ID still resolves;
- every paper's question count equals its catalog declaration;
- question IDs, order, options, answer indexes, explanations, and matching overrides are unchanged;
- premium access checks remain enforced;
- the one-time ICAR seed migration remains idempotent and does not duplicate existing database records;
- Jitendra seeding remains idempotent and preserves all eight set IDs;
- Handbook 23-set UI and its import workflow remain available;
- existing practice, exam, timer, leaderboard, live quiz, admin, and reporting tests continue to pass;
- provider failure does not corrupt or delete existing database content.

Use SHA-256 manifests for source and private payloads. Compare normalized data only where serialization differences are explicitly expected; otherwise require exact hashes.

### Phase D — Staged review only

1. Implement the provider and tests on this branch.
2. Run CI and review all changed files.
3. Validate against a non-production environment and a copy of the database.
4. Confirm premium access, all test IDs, and all feature flows.
5. Obtain explicit owner approval for a precise public-data removal and Git-history plan.
6. Only after separate approval, plan public-tree cleanup. Do not force-push or rewrite history without explicit confirmation.
7. Production deployment remains prohibited unless separately requested.

## Current decision

No runtime files, data files, licenses, README content, or Git history have been changed by this plan. No feature has been removed. No production deployment has been triggered.

## Additive provider-boundary work (branch only)

The following files were added on `codex/premium-data-migration-plan`:

- `premium_data_provider.py`: a read-only local adapter that preserves the existing catalog, paper, matching-override, ICAR seed-bundle, and Handbook asset payload shapes. It validates catalog IDs and filenames, paper identity and question count, and applies matching overrides to a deep copy so source payloads are not mutated.
- `tests/test_premium_data_provider.py`: eight unit tests covering the local adapter's compatibility and integrity checks, including path-traversal rejection, question-count mismatch, and source-file immutability.

This is a tested-by-design development scaffold, **not yet connected to `bot.py`**. Existing runtime loaders, startup seeding, database migrations, API routes, and Mini App assets remain unchanged. The Jitendra seed remains on its current embedded, checksum-verified implementation; a private provider adapter for it is not yet implemented.

The repository's current Python Actions workflow does not target this development branch, and no local test runner was available in this GitHub-only editing step. Therefore the eight tests have been added but **have not been executed**. Do not describe them as passing. The next step is to run the new tests and the full existing suite in an isolated checkout, then review a Jitendra seed adapter and integration points before changing any runtime caller.

No production deployment, merge, PR, data deletion, history rewrite, or feature removal was performed.

## CI validation status (updated 2026-12-26)

- The isolated provider workflow ran successfully on commit `86e8c8255811c968d5286164f18acd861c71d885`: Python compilation and the eight premium-provider integrity tests completed successfully.
- The same workflow's unittest-discovery variant ran successfully on commit `b4400330d1f72069c9779050a5359dfe11186fbf`.
- The workflow has now been extended to compile the application, install the existing test dependencies, run the eight provider tests, and run the complete existing unittest suite. The latest workflow-file change is commit `bf7a97acb6ce422e549e484c5bd08f421ca7ba41`; **that expanded full-suite job has not yet run**, so no full-suite pass is claimed.
- The GitHub Actions run history currently shows successful runs for the two earlier commits only. The expanded workflow's result must be checked before runtime integration.

