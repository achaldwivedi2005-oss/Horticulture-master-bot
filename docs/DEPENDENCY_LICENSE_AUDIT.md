# Dependency and Third-Party License Audit

**Status: preliminary inventory only — no license compatibility conclusion has been made.**

This document records the direct Python dependencies declared in `requirements.txt` on the `codex/premium-data-migration-plan` branch. It is not a completed legal review, an SBOM, or proof that the repository is ready for an OSI-approved open-source license.

## Direct dependency inventory

The version constraints below are copied from the current requirements file. Package license identifiers, copyright notices, attribution obligations, patent terms, and transitive dependency licenses have **not yet been independently verified**.

| Declared requirement | Scope / review needed | Audit status |
|---|---|---|
| `python-telegram-bot[job-queue]==21.6` | Core Telegram bot framework and optional job-queue dependencies | Pending |
| `httpx>=0.27.0` | HTTP client and transitive dependencies | Pending |
| `google-genai[httpx]>=3.8.0` | Google GenAI SDK and optional HTTP dependencies | Pending |
| `openpyxl>=3.1.0` | Spreadsheet read/write library | Pending |
| `python-docx>=1.1.0` | DOCX document library | Pending |
| `reportlab>=4.0.0` | PDF generation library | Pending |
| `Pillow>=10.0.0` | Image processing library | Pending |
| `PyPDF2>=3.0.0` | PDF processing library | Pending |
| `PyMuPDF>=1.24.0` | PDF/rendering library; verify its exact licensing and distribution obligations | Pending |
| `pytesseract>=0.3.10` | Python OCR wrapper; separately review the external Tesseract executable/data | Pending |
| `xlrd>=2.0.1` | Excel reading library | Pending |
| `cryptography>=42.0` | Cryptographic library and bundled/native components, if any | Pending |
| `psycopg2-binary>=2.9.9` | PostgreSQL adapter binary distribution and bundled components | Pending |

## Required checks before choosing an OSS license

1. Generate a reproducible software bill of materials (SBOM) for the exact supported deployment environment, including all resolved direct and transitive packages.
2. Capture exact installed versions and authoritative license metadata from package metadata and upstream project license files. Do not infer a license solely from a package name or a classifier.
3. Review all license texts and notices for compatibility with the proposed project license, including attribution, notice retention, source-disclosure, patent, trademark, and redistribution requirements.
4. Review optional extras, platform-specific wheels, native libraries, OCR executables/language data, and any system packages installed outside pip.
5. Review vendored, copied, generated, embedded, and downloaded code/assets separately from package dependencies.
6. Add a third-party notices file only after the exact components and required notices have been verified.
7. Repeat the scan in CI against the resolved lockfile/environment and define a process for reviewing dependency changes.

## Repository content requiring separate provenance review

Dependency license checks do not establish rights to repository content. Separately document the origin, author, license/permission, and redistribution status for:

- Premium question banks, previous-year papers, explanations, answer keys, and matching overrides.
- Handbook/test-series content and embedded seed datasets.
- Images, logos, fonts, icons, QR codes, and other media.
- Any copied snippets, templates, sample files, or generated assets.

A private backup is a preservation measure; it does not grant copyright or redistribution rights and does not remove copies already present in public Git history, forks, clones, archives, or caches.

## Release gate

Do not replace the current proprietary `LICENSE` or describe the repository as an approved open-source release until:

- ownership and redistribution rights are documented for all project-owned and third-party content;
- the dependency and transitive-license review is complete;
- premium-content separation is implemented and tested without deleting source data or breaking existing features; and
- the maintainer explicitly approves the licensing and release plan.

No files, question data, database records, or production services are changed by this audit document.
