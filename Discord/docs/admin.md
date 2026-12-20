# Quello Admin — Documentation

## Installation
1. Python 3.11+ (or Docker). `pip install -r requirements.txt` (disnake, aiosqlite, aiohttp).
2. Copy `.env.example` to `.env`: `DISCORD_TOKEN`, `GROQ_API_KEY`, optional `LLM_API_URL`, `LLM_MAX_TOKENS`, `DASHBOARD_SITE_URL`.
3. `python bot.py` — the database is created/migrated automatically on start (a rotating backup is made first).

## Configuration
- Discord Developer Portal: enable Message Content Intent; OAuth2 redirect `https://qotd.xipho.ru/auth/callback`.
- The Bot Owner ID comes from the Discord application owner (`config.BOT_OWNER_ID`) — server-side verified, never from client input.
- LLM: questions are generated through the configured provider (`GROQ_API_KEY`, `LLM_API_URL`); the prompt is medium-complexity, category-aware, with bounded validation retries.

## Database
Single SQLite file (path in `config.DATABASE`). Migrations run on start: idempotent `CREATE TABLE IF NOT EXISTS` + `ALTER TABLE` guards (inactivity period, answer-text archive, 9 privacy toggles, portal settings). A rotating backup is created before migrations. Do not edit the schema by hand.

## Administrative access
- Discord: Administrator for `/setup`; qotd_manager_role for day-to-day work.
- Website: the Admin Panel opens from every permitted page (burger menu → Admin Panel); access requires the Bot Owner or the developer team (server-side verification against the Discord Team).
- The Admin Panel contains the real administrative tooling (overview, servers, announcements, technical work, sessions, diagnostics); the old «labs» are gone.

## Logs and backups
- `logs/` — bot logs; `logs/reset` clears guild logs.
- Backups: `backups/` — created automatically before migrations (rotating).

## Updates
Replace the changed files, restart the container/process; migrations apply on start. Bump website asset versions (`?v=`) when shipping site changes.

## Troubleshooting
- 401 on the site → sign in again (session expired).
- «Portal is not available» → the owner has not enabled the Server Portal.
- Scheduled QOTD not publishing → check `GROQ_API_KEY`, the schedule timezone, and the daily limit (1/server/UTC day).
- Achievements not unlocking → unlocks are global per user; check the achievement settings and the answer recording (Message Content Intent must be enabled).
