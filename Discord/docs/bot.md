# Quello Bot — Documentation

Version: 13.12.2026 · Stack: Python 3.11+, disnake, aiosqlite, aiohttp, SQLite, Docker

## Commands (29 slash commands)

### Setup and configuration (Administrator)
- `/setup` — initial server setup (channels, roles, language; includes the inactivity auto-leave period and the qotd_manager role). Requires **Administrator**.
- `/config` — change the same settings later. Administrator or the `qotd_manager_role`.
- `/maintenance` — maintenance mode (pause publishing). Administrator / qotd_manager.
- `/lock` — QOTD lock mode. Administrator / qotd_manager.

### QOTD
- `/qotd` — publish a question (author = the user who ran the command). Honors the daily limit (1 QOTD/server/UTC day); **Bot Owner and Server Owner may bypass**. Takes NO category parameter.
- `/random_qotd` — AI-generated question; optional `category` (No Category / Gaming / Love / Life / Fantasy / Dreams / this server's custom categories). No category = a general question with `category_id = NULL`; a category is never assigned automatically.
- `/edit`, `/delete`, `/info`, `/history` — manage or inspect QOTDs.
- `/qotd_category` — view/assign categories on a QOTD.

### Scheduled QOTD
- `/schedule_qotds` — configure schedule (local time, timezone, interval, optional fixed question, optional `category`). Published by **Quello Bot** as the author. Consumes the daily limit.
- `/schedule_config` — inspect the current schedule.

### Community
- `/suggest` — submit a question suggestion.
- `/suggestions` — review queue (moderators approve/reject; the author gets a DM with the decision).
- `/leaderboard`, `/global_leaderboard` — server and cross-server rankings (answers / posted questions / streak). Members with «leaderboard participation» off are excluded.
- `/question_week` — weekly activity summary.

### Stats and logs
- `/stats` — server statistics in the server's configured language.
- `/me` — personal profile card (avatar, stats, streak, achievements). Respects privacy settings.
- `/audit_log` — interaction audit log, entries numbered `#`.
- `/logs`, `/reset_logs`, `/reset` — logs and counters maintenance.

### Achievements
- `/achievements` — the catalogue browser: rarity-ordered list (worst → best) with a dropdown; selecting an entry shows its banner, rarity, conditions; «back» clears the banner. Unlocks are GLOBAL per user (all servers combined).
- `/achievement_settings` — achievement notifications settings.
- DM notifications are sent on unlock (can be configured).

### Server exit
- `/force_leave` — leave a server; the reason is announced in the community updates channel (public_updates_channel) and always duplicated to the server owner in DM; a failed DM never blocks the leave.

### Inactivity auto-leave
- Configured in `/setup` / `/config` / the dashboard: if no QOTD is posted for the chosen period (never / 1 / 3 / 6 / 12 months; default 3), Quello announces the fixed reason («the bot was not used for {period}») in the updates channel + owner DM and leaves.

## Privacy
See docs/website.md for the profile privacy model. Bot-side: `/me` respects privacy; leaderboard queries exclude opted-out members; DMs are sent only for unlock notifications and owner notices.

## Operations
- Docker image copies all required asset dirs (including `assets/achievements`).
- SQLite with automatic migrations on start (idempotent `ALTER`s); a rotating backup is created before migrations.
- Environment: `DISCORD_TOKEN`, `GROQ_API_KEY` (question generation), `LLM_API_URL`, `LLM_MAX_TOKENS`, `DASHBOARD_SITE_URL`. No secrets are stored in the repository.
