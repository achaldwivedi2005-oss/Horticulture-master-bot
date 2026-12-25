# Premium Data Runtime Audit

Status: read-only audit on `codex/premium-data-migration-plan`. This document does not change runtime behavior.

## Safety boundary

- No question-bank or seed data was changed.
- No existing feature or API contract was changed.
- No database migration was added or run.
- No production deployment was triggered.
- The public `main` branch was not modified.

## Verified runtime call sites

### ICAR Ph.D. JRF/SRF papers

In `bot.py`, the current loader block begins at approximately line 12563 and defines:

- `ICAR_PYQ_DATA_DIR`: local path `data/icar_phd_jrf_srf`.
- `load_icar_pyq_matching_overrides()`: reads `matching_overrides.json`, expects a dictionary, and caches it.
- `load_icar_pyq_catalog()`: reads `catalog.json`, requires a dictionary with a `tests` list, and caches it.
- `load_icar_pyq_static_test(test_id)`: resolves an existing test ID from the catalog, validates the filename and paper identity, checks the question count against the catalog, applies matching overrides, then caches the result.

Compatibility requirements:
- Preserve the current function names and return shapes.
- Preserve every catalog test ID and file mapping.
- Preserve question order, IDs, options, answer data, explanations and matching-list corrections.
- Keep the existing question-count validation.
- Do not silently return an incomplete paper if a private provider is unavailable.

### ICAR JRF seed migration

In `bot.py`, database initialization contains schema migration version 35. It reads `data/icar_pyq_seed.json` and imports datasets into `practice_questions` using `INSERT OR IGNORE`.

Compatibility requirements:
- Preserve migration version 35 semantics and retry behavior.
- Preserve generated question IDs, topic/exam/year metadata, access tiers, question order and question JSON.
- Keep the existing idempotent insert behavior.
- Do not mark the migration complete when the seed bundle was not fully imported.
- Do not run this migration as part of a code-only provider refactor.

### Handbook / Jitendra series

- `bot.py` imports `seed_jitendra_series` from `jitendra_series_seed.py` at module startup.
- The startup path calls `seed_jitendra_series(connect_database)`; its failure is logged while existing database data is left intact.
- `jitendra_series_seed.py` contains embedded compressed source snapshots for eight sets and validates compressed and decompressed SHA-256 checksums before publishing.
- `bot.py` serves `miniapp_handbook_series.js` through `/assets/handbook-series.js`.
- The browser script is also checked by the existing Mini App validation workflow.

Compatibility requirements:
- Do not remove or relocate the embedded source snapshots in this phase.
- Preserve all eight set identities and the seeder's checksum and idempotency checks.
- Preserve the Handbook Mini App asset URL and its existing UI/import behavior.
- Treat the seeder payload and the browser UI script as separate runtime dependencies.

## CI workflow observation

The current Python validation workflow runs on pull requests targeting `main` and pushes to `main`, `performance/**`, and `fix/**`. It does not run on pushes to `codex/premium-data-migration-plan`.

The Mini App validation workflow runs on pushes to one specific feature branch and pull requests targeting `main`. It does not run on pushes to this migration branch.

Therefore, a commit to this branch alone must not be described as having passed GitHub Actions. No pull request was opened as part of this audit.

## Implementation decision

A private remote provider cannot be safely selected yet: the repository's Render configuration shows a persistent disk mounted at `/var/data`, but no approved private object-storage or authenticated data-endpoint configuration has been selected. The current environment variable configuration does not establish a private premium-data source.

The next implementation step should be an additive provider interface with a local-file adapter and contract tests. It should initially be wired only behind the existing loader functions, retaining local-file behavior as the default. Remote private storage should remain out of scope until its hosting, credential, restore, integrity and failure behavior are explicitly designed and tested.

Do not remove public data files, change licensing, rewrite Git history, merge this branch, or deploy as part of this stage.
