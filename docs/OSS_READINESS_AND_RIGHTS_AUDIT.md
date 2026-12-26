# Open-Source Readiness and Rights Audit

Status: assessment only on `codex/premium-data-migration-plan`. This document does not grant licenses, remove content, change runtime behavior, or authorize a public release.

## Goal

Prepare the Horticulture Master application code for a possible recognized open-source release while keeping premium educational content and brand assets protected. This may support a future application to OpenAI's Codex for OSS program, but neither eligibility nor acceptance is guaranteed.

## Current verified blockers

1. **A scoped Apache-2.0 license has now been added on this development branch.** It is intended for eligible original application source code only; `LICENSE-SCOPE.md` excludes premium educational content, third-party materials, secrets and brand assets. File-by-file authorship/contributor-rights review is still open, so the entire repository must not yet be represented as fully audited OSS. A publicly visible GitHub repository is not automatically open source.
2. **README/license mismatch was present.** README said no LICENSE file existed even though a proprietary LICENSE file is present. The README has now been corrected on this development branch.
3. **Premium data is still in the public repository.** The private backup contains matching copies of the audited 20 files, but the public source files have not been removed. Existing clones, forks, caches and Git history are outside this branch's control.
4. **Third-party rights are not established by backup hashes.** Matching SHA-1 Git blob IDs prove byte equality at the time of comparison, not ownership, permission to redistribute, or permission to sublicense.
5. **Dependency license review remains open.** `requirements.txt` lists third-party packages, but a package list alone is not a completed license compatibility review. Transitive dependencies and any copied/vendor code or assets must also be reviewed.
6. **Brand rights need separate treatment.** Horticulture Master names, logo, visual identity and other marks should not be assumed to be covered by an eventual code license.

## Intended separation (proposal only)

| Material | Intended treatment | Current status |
|---|---|---|
| Original bot/backend code | Candidate recognized OSS license after rights and dependency review | Not licensed as OSS yet |
| Mini App application code | Candidate recognized OSS license after rights and dependency review | Not audited file-by-file yet |
| Premium ICAR/other question banks | Proprietary/private; do not include in public code release without rights confirmation | Still present in public repository |
| Paid test-series datasets and original explanations | Proprietary/private where owned; third-party source terms still apply | Still present in public repository |
| Student records, credentials, production DB and logs | Never publish | Must continue to be excluded |
| Horticulture Master brand/logo/trademarks | Separate brand/trademark policy | Not yet documented |

## Required gates before an OSS release

- [ ] Identify all authors and contributors; confirm that the project owner has the right to license each code file.
- [ ] Review repository history and copied snippets for third-party code and incompatible license notices.
- [ ] Generate a direct and transitive dependency inventory with exact versions and license identifiers.
- [ ] Audit image, font, document, PDF-derived and question-bank source rights.
- [ ] Identify all premium content and runtime dependencies without deleting or changing any content.
- [ ] Complete a private-data architecture that preserves existing test IDs, question IDs, order, options, answer keys, explanations, access tiers, and import workflows.
- [ ] Validate the provider against a non-production database copy and prove seeding is idempotent.
- [ ] Add a clear OSS license for eligible original code and separate proprietary notices for material not included in that license.
- [ ] Review Git history, forks, release archives and cached copies. Do not promise retroactive secrecy for data that was previously public.
- [ ] Obtain explicit owner approval for the exact public-tree changes and any history rewrite.
- [ ] Obtain separate explicit approval before opening a PR, merging, or deploying.

## Safe progress already verified

- Private backup repository `achaldwivedi2005-oss/Horticulture-master-private-data` is private.
- Twenty audited premium data/seed files had matching Git blob SHAs in the private backup at the time of verification.
- A read-only local provider and integrity tests exist on the development branch.
- CI completed successfully on commit `5df0fc3d4defccb4d49080960fa3c9a8bec8bec5`, including compilation, premium provider integrity tests and the full existing unittest suite.
- The provider is not wired into `bot.py`; production loaders and existing feature behavior remain unchanged.
- No PR, merge, production deployment, public data deletion or Git history rewrite has been performed.

## License change recorded

The owner approved Apache-2.0 for eligible original application code on the development branch. `LICENSE` now contains the Apache License 2.0 text, `LICENSE-SCOPE.md` records exclusions, and README describes the scoped license. This is not a blanket license for premium educational content, third-party materials, student data, or brand assets. The scope notice is not a substitute for file-by-file authorship/contributor-rights review and appropriate SPDX identification. Premium files remain in the public repository and runtime migration is incomplete. Do not open a PR, merge, rewrite history, remove data, or deploy without separate explicit approval.

## References

- OpenAI Codex for OSS: https://openai.com/form/codex-for-oss/
- OpenAI Codex for OSS documentation: https://developers.openai.com/community/codex-for-oss
- GitHub licensing guidance: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository
