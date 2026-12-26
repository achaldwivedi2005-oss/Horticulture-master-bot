# Premium Data Migration — Safety Plan

Status: private backup copy verified; runtime migration remains in development. No production changes are included.

## Non-negotiable safeguards

- Do not delete, overwrite, or rewrite any question-bank data.
- Do not remove or disable any existing bot, Mini App, quiz, test-series, reporting, or admin feature.
- Do not rewrite Git history or force-push without separate explicit approval.
- Do not deploy to production.
- Keep existing local-file loading paths working until a replacement has passed validation.
- Preserve question IDs, test IDs, question order, options, correct-answer indexes, explanations, matching overrides, access tiers, and metadata.
- Work only on `codex/premium-data-migration-plan` unless the owner explicitly authorizes otherwise.

## Private backup transfer — completed and verified

The private repository `achaldwivedi2005-oss/Horticulture-master-private-data` contains 20 copied premium content/seed files. Git blob SHA comparisons against the public source matched for all 20 files at the time of verification:

- `data/icar_phd_jrf_srf/catalog.json`
- `data/icar_phd_jrf_srf/matching_overrides.json`
- 15 ICAR Ph.D. JRF/SRF paper JSON files (2020–2024; Floriculture, Fruit Science, Vegetable Science)
- `data/icar_pyq_seed.json` (1,119 questions)
- `miniapp_handbook_series.js`
- `jitendra_series_seed.py`

This was a verified copy to a private backup repository. It was **not** a runtime cutover: the public repository still contains its source copies, and the running application still depends on local paths/modules. A private backup does not erase public Git history, forks, clones, archives, or caches. It also does not establish ownership or redistribution rights for third-party/source-derived material.

## Runtime dependency audit

The current application has direct dependencies on these paths/modules:

1. `bot.py` loads the ICAR Ph.D. JRF/SRF catalog, paper JSON files, and matching overrides from `data/icar_phd_jrf_srf/`.
2. `bot.py` imports `seed_jitendra_series` from `jitendra_series_seed.py` and calls it during startup.
3. `bot.py` imports the ICAR JRF seed migration from `data/icar_pyq_seed.json` during database initialization (schema migration version 35).
4. `bot.py` serves `miniapp_handbook_series.js` as the Handbook Mini App asset.
5. `public/icar-pyq.js` is Mini App feature logic and must not be confused with question-bank JSON data.

Removing or relocating these files before replacing all dependent loaders would break or change runtime behavior. UI scripts and private data payloads must be treated separately.

## Provider boundary — added, not integrated

`premium_data_provider.py` provides a read-only local adapter for:
- ICAR catalog retrieval
- ICAR paper retrieval by existing test ID
- matching-override retrieval
- ICAR seed bundle retrieval
- Handbook series asset retrieval

It validates catalog IDs/filenames, paper identity and declared question count, overrides, and seed-bundle structure. Matching overrides are applied to a deep copy so source payloads are not mutated.

The adapter is deliberately **not yet connected to `bot.py`**. Existing runtime loaders, startup seeding, database migrations, API routes, and Mini App assets remain unchanged. The Jitendra seed still uses its current embedded checksum-verified implementation; a private runtime provider for that seed has not yet been implemented.

## Integrity and compatibility validation

The provider test suite now contains 12 tests, including real-repository checks that:
- all 15 catalog papers resolve and match their declared question counts;
- all paper question IDs/source IDs, question text, options, correct-answer indexes, and explanations are preserved;
- the ICAR seed total matches its declared 1,119 questions;
- Jitendra's eight sets and 600 questions are recognized by the existing seeder.

The GitHub Actions workflow compiles the application and provider, installs the existing test dependencies, runs provider integrity tests, and runs the complete existing unittest suite. The latest checked workflow run on commit `5338c35276643e56372fe99ffd26703e334e299c` completed successfully:

- [GitHub Actions run #15 — successful](https://github.com/achaldwivedi2005-oss/Horticulture-master-bot/actions/runs/51910906131) on commit `3f66d698b27483ed776b90d55a8b5d95962b8c4b`.

Passing these tests validates the tested code paths and data-shape/integrity assertions. It does not independently certify the correctness of every educational answer or establish content ownership/licensing rights.

## Private runtime storage — decision still required

The next implementation phase must choose and validate a private runtime storage method before changing loaders. Candidates include a private object store or an authenticated private data endpoint, with credentials supplied only through host environment secrets. The Render configuration has a persistent disk mounted at `/var/data`, but no private runtime data cutover has been approved or implemented.

Any future provider must:
- authenticate server-side only;
- reject missing or invalid credentials clearly;
- validate payload schema and expected identifiers;
- cache verified data in memory or private persistent storage;
- never expose private credentials or raw object URLs to Mini App clients;
- fail closed for premium content rather than silently returning incomplete papers;
- preserve the existing local fallback until compatibility and non-production validation are complete.

Do not choose or configure a production storage destination without confirming backup/restore requirements and obtaining the owner's approval.

## Remaining migration gates

1. Complete the dependency and third-party license review documented in `docs/DEPENDENCY_LICENSE_AUDIT.md`.
2. Document provenance, ownership, permissions, and redistribution rights for each premium dataset and media asset.
3. Select a private runtime storage design and define backup/restore and access-control requirements.
4. Implement a provider for every existing premium data path, including the Jitendra seed, without changing public API/UI contracts.
5. Test exact content integrity, all existing test IDs/set IDs, premium access checks, and seed idempotency using a non-production database copy.
6. Run all existing feature tests and review every changed file.
7. Obtain explicit owner approval for any public-tree cleanup and Git-history plan. No history rewrite or force-push without separate approval.
8. Production deployment remains prohibited unless separately requested.

## Current decision

The private backup copy is complete and SHA-verified. Runtime data is **not yet private** because the application still reads public-repository files. No public data files have been deleted, no Git history has been rewritten, no features have been removed, no PR/merge has been made, and no production deployment has been triggered.


## Scoped Apache-2.0 license update

On the development branch, the project owner approved a scoped Apache License 2.0 change for eligible original application source code. The root `LICENSE` now contains Apache-2.0; `LICENSE-SCOPE.md` explicitly excludes premium educational content (including `data/`, `jitendra_series_seed.py`, and `miniapp_handbook_series.js`), third-party materials, student records/secrets, and brand assets. README was updated to explain the scope.

This does **not** mean the whole repository has completed a legal/ownership audit. File-by-file contributor rights, SPDX identification, direct/transitive dependency compatibility, and third-party content provenance remain open. Premium files remain in the public repository and the application runtime still reads those public files. The private backup does not retroactively make public copies private. No files containing question-bank content were deleted or modified, no history was rewritten, no PR/merge was created, and no deployment was triggered.


## Supabase private-storage adapter — added, not integrated

The linked Supabase project `Horticulture Master Storage` is active and has an existing private bucket named `horticulture-files`. A read-only inspection found that the bucket is currently empty, has a 25 MiB per-object limit, and its MIME allowlist does not yet include `application/json`. No bucket settings or objects were changed during this implementation.

Added on this development branch:

- `supabase_premium_data_provider.py`: server-side, read-only adapter that fetches ICAR JSON objects from the private bucket using the authenticated-object endpoint. It requires `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` only in the server environment, rejects non-HTTPS remote URLs, validates object paths, limits object size, and fails closed on missing required data, malformed JSON, or rejected credentials.
- `tests/test_supabase_premium_data_provider.py`: seven tests covering successful private-object reads, server-only credential headers, optional override/seed objects, missing required objects, malformed JSON, missing configuration, and path traversal.
- `scripts/upload_premium_data_to_supabase.py`: validates the ICAR catalog, all referenced papers and the 1,119-question seed bundle, then prints a dry-run upload plan by default. Actual uploads require the explicit `--upload` flag. Existing objects are never overwritten.

The CI workflow now compiles the adapter/uploader and runs the new provider tests in addition to the existing integrity and full unittest suites. Local isolated tests for the new adapter passed (7 tests). GitHub Actions run #20 completed successfully: compile, existing premium-data integrity tests, the seven private Supabase provider tests, and the complete unittest suite all passed. [Run #20](https://github.com/achaldwivedi2005-oss/Horticulture-master-bot/actions/runs/51913327637).

### Not yet migrated / important boundaries

- The new Supabase adapter is **not wired into `bot.py`**. Production and development runtime loaders still use the existing local repository files.
- No premium files have been uploaded to Supabase. The bucket is empty.
- Before uploading JSON, the bucket's MIME allowlist must be updated to include `application/json`; this has not been changed.
- The uploader covers the ICAR catalog/papers, matching overrides and ICAR seed JSON only. The Jitendra compressed seed module still requires a separate data/code separation design. The Handbook Mini App JavaScript is feature/UI code and must be reviewed and separated from any embedded content before moving it.
- The private service key must never be placed in Mini App JavaScript, public repository files, browser storage, or client-visible responses.
- No database migration, live bucket setting change, upload, runtime cutover, PR, merge, history rewrite, or production deployment was performed.

The next safe sequence is: resolve the JSON MIME policy; run the uploader in dry-run mode against the verified source tree; upload to the private bucket without overwrite; compare remote object hashes/decoded payloads to the source; then add a non-production-only provider integration test and compatibility checks. Only after those gates pass should a separately approved runtime cutover be considered.
