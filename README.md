 Horticulture Master Prime v34

Readable single-file Telegram bot source with an embedded Telegram Mini App HTTP backend.

## Repository contents

- `bot.py` — bot and Mini App backend in one Python file.
- `requirements.txt` — Python dependencies.
- `render.yaml` — Render deployment blueprint; process starts with `python bot.py`.
- `branding_assets/` — supplied QR and branding images used by document customization.

## GitHub and deployment

1. Upload this folder's contents to a new GitHub repository.
2. In Render, create a Blueprint from that repository and attach a persistent disk at `/var/data`.
3. Set `BOT_TOKEN`, `MINI_APP_URL` (an HTTPS URL for this service), and `RENDER_DISK_PATH=/var/data` in Render's environment settings.
4. Configure the Telegram Mini App domain to match the HTTPS host.
5. Keep generated databases, encryption keys, and runtime folders out of Git. `.gitignore` excludes them.

Do not commit bot tokens, AI provider credentials, the database, or the AI encryption key. Provider credentials are configured through the admin private chat in the bot.

## Included functionality

The source carries forward the v32 bot code and adds additive v33 database tables, Telegram `initData` authentication, a responsive Mini App shell, gallery metadata and image access filters, consent-aware gallery drafts, and a server-timed mock-test attempt flow with answer persistence and server-side scoring.

## Limitations

This is a development build, not a complete implementation of every requested v33/v34 feature. Full gallery administration and Telegram publication/scheduling, the complete CBT authoring and reporting suite, and digital certificate generation/verification remain unfinished. Review and test before production deployment.

Python could not be run in the authoring environment, so no compile or workflow checks are claimed for this package.
