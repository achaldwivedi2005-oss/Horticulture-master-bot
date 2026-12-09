# Horticulture Master — Persistent Project Context

Last updated: 2026-12-10
Repository: `achaldwivedi2005-oss/Horticulture-master-bot`
Default branch: `main`

This file is the durable handoff note for future maintenance sessions. Read it before making changes. It records product requirements and preservation rules; it is not a claim that every requested feature is already implemented.

## Current repository baseline

- Main bot implementation: `bot.py`
- Telegram Mini App frontend: `miniapp_chess.js`
- Deployment: Render, configured by `render.yaml`
- Current README identifies the application as Horticulture Master Prime Bot v37.0 (Supabase edition).
- Database: Supabase PostgreSQL via `DATABASE_URL`; SQLite fallback for local development.
- Render persistent disk is mounted at `/var/data` for media and generated files.
- Dependencies are in `requirements.txt`; PyMuPDF is already listed.
- Do not assume the production service has deployed a branch or commit merely because it exists in GitHub.

## Non-negotiable preservation rules

1. Inspect the current implementation, existing settings, routes, handlers, database schema and latest commit before editing.
2. Continue from the existing code. Do not scaffold a replacement bot, recreate menus, or overwrite existing configuration.
3. Make additive, backward-compatible changes wherever possible.
4. Never delete, reset, truncate, or silently migrate existing users, quizzes, attempts, results, premium records, sessions, poll data, files or branding.
5. Preserve existing commands, callback handlers, Mini App routes, quiz formats, database tables and report formats unless the owner explicitly requests a change.
6. Keep secrets out of Git: Telegram bot tokens, admin IDs when sensitive, database URLs, API keys, encryption keys and hosting credentials. Use environment variables / secret storage.
7. Prefer a feature branch and preview/staging validation. Do not change production deployment settings or push risky changes directly to `main` without an explicit request.
8. Before calling work complete, run the relevant static checks/tests and report what was and was not verified. Never claim a live Telegram or Render test unless it actually ran.

## Product area A — Customize Menu / document customization

Maintain the existing Customize Menu and its saved configuration. The owner expects customization controls for:

- Add, edit, remove, enable and disable configurable links.
- Add, replace, position and remove images, QR codes and signatures.
- Theme/colour and layout/placement controls.
- Separate Word and PDF document styles.
- Keep document/report branding separate from the Mini App's main logo and other branding assets.
- Existing logos, signatures, QR assets, templates, positions and user-selected settings must persist across updates and restarts.
- Avoid asking the owner to upload the same branding assets repeatedly when the existing saved asset is available.
- Do not move or replace an asset globally when it is intended only for one document type or one placement.

Before changing this area, locate the actual handlers, storage/configuration keys and UI in the current code. Preserve backward compatibility with existing saved settings.

## Product area B — Admin Telegram Bot / administration controls

Maintain the existing admin bot and its saved configuration. Expected management areas include:

- Quiz sections, question banks and subject management.
- Add, edit and delete questions/quizzes with safeguards against accidental bulk deletion.
- Enable/disable individual features and sections.
- Test/quiz settings: duration, per-question timer, marks, negative marking and session controls.
- Results, ranks, attempt history and report generation.
- User management and Prime/premium membership.
- Announcements and broadcast controls.
- Reports/exports and operational status.
- Animations and visual effects, with independent feature-wise ON/OFF controls.

These are product requirements, not proof that each control is already present. Audit the existing implementation first and list gaps rather than replacing working functionality.

## Mini App and quiz product conventions to preserve

- Mock Test and Previous Year Questions are separate sections, grouped under one common menu entry when that navigation is being changed.
- PYQ question numbering/IDs must be visible in the rendered question format (for example, `Q6.`).
- PYQ explanations are optional.
- Question import should support the formats already implemented; validate parsed questions and answers instead of silently assigning option 1 when an answer is missing.
- A detected question count (for example, 120) is not proof that all answer keys were parsed correctly. Missing/ambiguous answers must be reported for correction.
- Test Series and Mini Quiz should remain distinct quiz types, with explicit destination selection when adding questions to a bank.
- Guest/Prime access rules must be changed only according to the owner's latest explicit instruction; do not infer or broaden permissions.
- Existing report-card branding and report history must remain intact.

## Data and deployment safeguards

- README v37.0 documents Supabase as the production database and SQLite as a local fallback.
- Keep the original SQLite backup until Supabase-backed operation has been verified.
- Render disk remains necessary for uploaded/generated media and documents.
- Preserve existing environment variable names and deployment commands unless a migration is explicitly planned.
- Do not commit private database dumps, Telegram user exports, generated personal report cards or secrets.
- Database changes require a reviewed, reversible migration and verification against existing records.

## Work log template

For each future task, append a dated entry below with:
- Requested behavior.
- Files/handlers/settings inspected.
- Files changed and why.
- Migration or configuration impact.
- Tests run and results.
- Deployment status (not deployed / preview / production verified).

## Work log

### 2026-12-10 — Persistent project handoff created
- Added this document on a separate documentation branch.
- Recorded current repository baseline and the owner's Customize Menu/Admin Bot preservation requirements.
- No application code, database, production service or existing user data was changed.
