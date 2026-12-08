# Horticulture Master Prime Bot v37.0 — Performance changes

This release is additive. It does not reset, migrate, or delete application data and does not change the existing SQL schema.

## Changes
- Reuses PostgreSQL connections through a bounded, thread-safe psycopg2 pool (default maximum 8; override with DB_POOL_MAX).
- Keeps SQLite as the local-development fallback.
- Moves periodic full-state database writes off the Telegram asyncio event loop using asyncio.to_thread.
- Takes a consistent in-memory snapshot before writing and excludes runtime-only timer task objects from persisted sessions.
- Fixes autosave dirty-flag ordering so updates arriving during a save request another save.
- Uses ThreadingHTTPServer for the health endpoint and Mini App API so one slow request does not serialize all HTTP requests.
- Retains existing bot commands, handlers, database tables, Mini App routes, quiz features, gallery, mock tests, report generation, and data formats.

## Deployment notes
- Existing environment variables remain unchanged.
- Optional DB_POOL_MAX defaults to 8; no new secret is required.
- No SQL migration is required.
- Review and test this branch before merging to production.
- After deployment, verify /ready, /start, profile/history, live quiz poll handling, report-card generation, Mini App mock-test start/answer/submit, and Supabase connectivity.
- Monitor logs for database save failures, connection-pool exhaustion, and Telegram network errors.
