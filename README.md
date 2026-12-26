# Horticulture Master

An educational Telegram bot and Mini App designed to help horticulture students practise, revise and prepare for competitive examinations through quizzes, test series and learning tools.

> **Project status:** Actively maintained. Features and configuration may evolve as development continues.

## Overview

Horticulture Master brings exam-preparation activities into one place. The project combines a Python-based Telegram bot, a web-based Telegram Mini App and a database layer that supports local development as well as hosted deployments.

The repository contains the bot application, Mini App interface assets and scripts, question-management utilities, reporting modules and deployment configuration.

## Key capabilities

### Student learning
- Topic-based practice and quiz experiences.
- Live quizzes with poll-based participation and result reporting.
- Mock-test and test-series workflows through the Mini App.
- Student profiles, progress/history and performance reports.
- Generated reports and downloadable study/test documents.

### Administration and content management
- Admin tools for managing quizzes and question content.
- Question Studio and question-import utilities.
- Quiz scheduling and live-quiz controls.
- Group and member-management utilities.
- Reporting tools for reviewing quiz participation and performance.

### Platform and infrastructure
- Telegram Bot API integration using `python-telegram-bot`.
- Telegram Mini App and HTTP API components.
- PostgreSQL support through Supabase.
- SQLite fallback for local development when `DATABASE_URL` is not configured.
- Persistent storage support for generated files and application assets.
- Optional Google Gemini integration for AI-powered workflows.

## Technology stack

| Area | Technology |
|---|---|
| Bot backend | Python |
| Telegram integration | python-telegram-bot |
| Database | PostgreSQL (Supabase) / SQLite fallback |
| Database driver | psycopg2 |
| Mini App | JavaScript and web technologies |
| AI integration | Google Gemini API |
| Hosting configuration | Render |

Dependencies are listed in [requirements.txt](requirements.txt).

## Repository structure

| Path | Purpose |
|---|---|
| `bot.py` | Main Telegram bot application and service entry point |
| `requirements.txt` | Python dependencies |
| `render.yaml` | Render service and environment configuration |
| `public/` | Public-facing Mini App assets |
| `miniapp_*.js` | Mini App interface and feature modules |
| `question_studio.py` | Question-management and import functionality |
| `live_quiz_*.py` | Live-quiz reporting and document-generation modules |
| `data/` | Project data and seed resources; check the rights and privacy of every file before redistribution |
| `tests/` | Project tests |

The repository layout may change as modules are reorganised.

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/achaldwivedi2005-oss/Horticulture-master-bot.git
cd Horticulture-master-bot
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Set configuration in your local environment or an untracked `.env` file loaded by your own development setup. Never commit credentials.

| Variable | Purpose |
|---|---|
| `BOT_TOKEN` | Telegram bot token |
| `DATABASE_URL` | PostgreSQL connection URI; when omitted, the application can use its SQLite local-development fallback |
| `GEMINI_API_KEY` | Google Gemini API key for AI-related functionality |
| `MINI_APP_URL` | Public URL of the Telegram Mini App |
| `RENDER_DISK_PATH` | Persistent file-storage path in the hosted environment; Render configuration uses `/var/data` |
| `DB_POOL_MAX` | Optional PostgreSQL connection-pool limit; defaults to 8 in the documented performance configuration |

For a local SQLite-based run, configure at least `BOT_TOKEN`. Add the other variables when the corresponding services are being used.

### 5. Start the bot

```bash
python bot.py
```

Keep the terminal open while the bot is running. For Telegram Mini App functionality, configure a reachable Mini App URL and the required hosting/API settings.

## Database and deployment notes

- For hosted PostgreSQL, configure `DATABASE_URL` with the connection URI provided by your Supabase project.
- Keep database credentials and API keys in the hosting provider's secret/environment settings.
- The Render blueprint in `render.yaml` installs dependencies with `pip install -r requirements.txt`, starts the application with `python bot.py`, and uses `/ready` as its health-check path.
- The configured Render persistent disk is mounted at `/var/data`; use it for files that must survive service restarts.
- If migrating an existing SQLite database, take a backup first and verify the migration and application behaviour before removing or replacing any source data.
- Do not run database migrations against a production database without reviewing the SQL and confirming that a backup is available.

## Security and privacy

This project may process Telegram identifiers, profile information, quiz responses and other student-related records.

- Never commit `BOT_TOKEN`, `GEMINI_API_KEY`, database URLs, passwords, encryption keys or other credentials.
- Do not publish production database exports, SQLite databases, private migration dumps, logs or student records.
- Review every file under `data/` before making the repository public. Only publish datasets and question material that you own or have permission to redistribute.
- If a credential has ever been committed, removing it from the latest file is not enough: revoke/rotate it and review the Git history.
- Use least-privilege credentials and restrict access to production services.

## Contributing

Bug reports, focused fixes and improvements are welcome. Before opening a pull request:

1. Explain the problem and the proposed change.
2. Keep changes scoped and avoid unrelated feature removals.
3. Test the affected bot, Mini App or reporting workflow.
4. Do not include secrets, private user data or material you do not have permission to share.

Please use GitHub Issues to report reproducible bugs or suggest improvements.

## License and content rights

Eligible original application source code is being made available under the
[Apache License 2.0](LICENSE), subject to the file-scope limits in
[LICENSE-SCOPE.md](LICENSE-SCOPE.md). Apache-2.0 permits use, modification,
distribution and commercial use subject to its terms.

**Premium educational content is not open source and is not licensed by
Apache-2.0.** This includes question banks, ICAR papers, paid test-series
content, explanations, seed datasets, and the identified premium content
loader/seed files. Third-party papers, source-derived questions, images,
fonts and other assets remain subject to their owners' terms. Horticulture
Master / Agriculture Master names, logos and trademarks are also excluded.

The private backup contains verified copies of selected premium files, but
the original files remain in the public repository and the bot runtime still
reads from those public-repository files. The private backup does not make
those public copies private or establish redistribution rights. Do not treat
the premium-data migration as complete.

This is a scoped code-license change on the development branch. File-by-file
authorship, contributor-rights, dependency and third-party-content reviews
remain necessary before presenting the whole repository as a fully audited
open-source release or submitting it as such to an OSS program.

## Maintainer

Maintained by the Horticulture Master project team.

- GitHub: [@achaldwivedi2005-oss](https://github.com/achaldwivedi2005-oss)
- Repository: [Horticulture-master-bot](https://github.com/achaldwivedi2005-oss/Horticulture-master-bot)