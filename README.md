# Horticulture Master Prime Bot v37.0 — Supabase edition

## What changed
- The bot can use Supabase PostgreSQL through `DATABASE_URL`.
- SQLite remains available for local development when `DATABASE_URL` is not set.
- Bot database access and the Telegram Mini App API use the same PostgreSQL connection adapter.
- Existing quiz, user, group, session, poll, premium and system records are retained when imported into Supabase.
- The Render persistent disk remains necessary for media, generated documents, gallery files and the AI encryption key.

## One-time data migration
1. Open the Supabase project → **SQL Editor** → **New query**.
2. Run the supplied `supabase_migration.sql` file from the separate migration package. It contains the schema and the records from the supplied SQLite database.
3. Confirm the query succeeds. The import uses conflict-safe inserts; it does not overwrite rows already present with the same primary keys.
4. Keep the original SQLite database as a backup until the bot has been verified against Supabase.

**Privacy:** the data-import SQL contains Telegram user IDs, names/usernames and quiz data. Keep it private. Do not commit that data file to GitHub or share it publicly.

## Render configuration
1. In Render → your service → **Environment**, set `DATABASE_URL` to the Supabase PostgreSQL connection URI.
2. Prefer the Supabase **Session Pooler** URI if Render cannot connect to the direct database host; use the connection details supplied by your Supabase project.
3. Keep `BOT_TOKEN`, `GEMINI_API_KEY`, `MINI_APP_URL` and `RENDER_DISK_PATH=/var/data` configured as before.
4. Deploy the branch after the migration SQL has completed successfully.
5. Check Render logs, then test `/start`, existing quizzes, profiles, reports and Mini App mock-test endpoints.

## Important
- Never put `DATABASE_URL`, bot tokens or API keys in source code or Git.
- Do not delete the original SQLite backup until the Supabase-backed deployment has been tested.
- The repository intentionally excludes the SQLite database; the private data import is provided separately.
- Supabase stores relational data. The Render disk is still used for uploaded/generated files.
