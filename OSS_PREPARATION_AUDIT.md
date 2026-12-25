# Horticulture Master — OSS Preparation Audit

**Branch:** `oss-preparation`  
**Audit source commit:** `16778045a08f9874517521fcd99e5e03c0f651c1` (`main`)  
**Private backup:** `achaldwivedi2005-oss/Horticulture-master-private-data`

## 1. Data backup status

A private backup was created and the Git blob SHA values were compared against the source repository.

- 15 ICAR Ph.D. JRF/SRF paper JSON files: exact SHA matches.
- ICAR Ph.D. JRF/SRF `catalog.json` and `matching_overrides.json`: exact SHA matches.
- `data/icar_pyq_seed.json`: exact SHA match.
- `jitendra_series_seed.py`: exact SHA match.
- `miniapp_handbook_series.js`: exact SHA match.

**Total: 20 of 20 backed-up assets verified by exact Git blob SHA.**  
The private repository also contains `BACKUP_MANIFEST.md` documenting the file hashes.

The ICAR Ph.D. JRF/SRF catalog declares 15 papers and 1,800 questions. The separate ICAR JRF seed file declares 1,119 questions across nine datasets, all marked premium.

## 2. Runtime dependencies that must be preserved

The current application directly depends on local repository files:

- `bot.py` reads `data/icar_pyq_seed.json` during the one-time schema migration (version 35).
- `bot.py` reads `data/icar_phd_jrf_srf/catalog.json`, paper JSON files and `matching_overrides.json` to load ICAR Ph.D. JRF/SRF static tests.
- `bot.py` imports `seed_jitendra_series` from `jitendra_series_seed.py`.
- `bot.py` serves `miniapp_handbook_series.js` as the Handbook Mini App asset.

Therefore, simply removing or relocating these paths would break seeding, ICAR paper loading, or the Handbook asset route. Any future content-protection work must first add a compatible private runtime data source, retain stable IDs and schemas, and pass regression tests.

## 3. Licensing and documentation findings

- The current root `LICENSE` is a Proprietary Software License / All Rights Reserved notice. It is not an open-source license.
- The current `README.md` incorrectly says that no `LICENSE` file is included. This mismatch must be corrected.
- A mixed-license proposal must clearly separate original software code from premium question banks, embedded question data, branding, images and third-party materials.
- The ICAR seed JSON identifies source PDFs by filename. Ownership and redistribution permissions for each third-party source must be checked before applying any license to the question content.
- Do not assume that public visibility grants redistribution rights or that the project owner can relicense third-party material.

## 4. Safety and security observations

- The source tree contains 53 tracked blobs at the audit commit.
- A limited scan of the current main-branch `bot.py`, README, Render configuration and requirements did not find obvious hard-coded Telegram bot-token, Google API-key or OpenAI API-key patterns. This is not a complete secret or Git-history audit.
- The README itself warns that student records, database exports, credentials and private migration dumps must not be published.
- Payment QR and signature/branding image assets are present in the public tree and should receive a separate ownership/privacy review. No such files were changed.

## 5. Non-destructive work rules

- Do not delete or overwrite any quiz, question bank, question ID, answer, explanation, matching data, student record or existing feature.
- Do not remove any tracked source file or rewrite Git history as part of this audit.
- Do not change production configuration or trigger a production deployment.
- Keep all future OSS preparation isolated to this branch until the user reviews and approves the changes.
- Before any runtime migration, create and verify a rollback path and run regression tests for live quiz, practice mode, exam mode, timers, reports, leaderboards, premium access and ICAR/Handbook test loading.

## 6. Next safe steps

1. Decide the exact code license and document explicit exclusions for premium data, branding and third-party materials.
2. Correct the README/license mismatch on this branch.
3. Design a private runtime data mount or authenticated data source with a local-development fallback.
4. Add tests proving the current and private data loaders return identical question IDs, answers, explanations and matching rows.
5. Only after all tests pass, consider a reviewed migration plan. No deletion or production deployment is authorized by this audit.
