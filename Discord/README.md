# QOTD-bot-discord

A Discord bot that posts a Question of the Day (QOTD) with per-server language, counters, statistics, server and global leaderboards, history, and logs.

## Changelog (December 20, 2026, +8)

- TTL read-cache for the Dashboard API (20 s) with invalidation on every publish/edit/delete/reset/config/wipe; feedback N+1 fixed with a single JOIN; Discord member-role checks cache extends from 60 s to 5 min.
- Answer-archive search: personal profile (private, `?q=`) and the public server portal (`?q=` over the question archive) filter by question or answer text.
- Global analytics page: "Download PNG" renders the totals and the four growth charts to an image, and every windowed stat card shows a delta against the previous, equal-length period.
- The bot owner receives a DM receipt for every `wipe_all_data` (from the Admin Panel and from the slash command).
- Wipe trash: wiped rows are kept in SQLite for 7 days (batch id, JSON rows); `POST /api/creator/undo-wipe` and the `/undo_wipe` slash command restore a batch, and the server dashboard danger zone lists/restores batches for the bot owner. `wipe_all_data` now also erases global achievements (kept in the trash, restorable); audit logs are never touched.
- Weekly summary: owners enable it in Dashboard settings (shown after the initial setup). Every Monday 12:00 UTC the bot posts last week's QOTD count, answer count and top-3 responders to the configurable weekly-summary channel (Dashboard setting and /config editor; falls back to the QOTD channel), guarded by an ISO-week state table so restarts never double-post.
- `/qotd` preview step: the command now answers with an ephemeral preview (question, target channel, who gets pinged, language, category) with Publish / Cancel buttons and a "What do you want to change?" dropdown (question via modal, language, channel, ping mode incl. as-configured / none / @everyone / @here / mention-role). Nothing is written to the database until Publish; idle previews expire after 4 minutes. All texts in five languages; component callbacks answer within the 3-second window (defer first).
- Front-end versions bumped: dashboard.js v10, auth-common.js v10, analytics.js v3, analytics.css v2, server-portal.js v5, server-portal.css v3.

## Token security

Never commit your Discord bot token. Set `DISCORD_TOKEN` in the environment (locally or via `.env`, which is git-ignored). The tokens that were previously committed must be revoked and regenerated in the [Discord Developer Portal](https://discord.com/developers/applications).

## Running with Docker (recommended)

1. Create your env file from the template:

   ```bash
   cp .env.example .env
   ```

2. Put your bot token into `DISCORD_TOKEN` in `.env`.

3. Start the bot:

   ```bash
   docker compose up -d
   ```

The SQLite database lives in the named Docker volume (`qotd-data`), so data survives container restarts. Daily backups are written to a separate named volume (`qotd-backups`). This isolates accidental deletion/replacement of the database volume, but both volumes still reside on the same Docker host; configure an external host mount or off-site sync for disk-loss protection. Check the logs with:

```bash
docker compose logs -f
```

## Running without Docker

1. Install Python 3.10+ and the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Set the `DISCORD_TOKEN` environment variable and run the bot:

   ```bash
   export DISCORD_TOKEN="your-token"
   python bot.py
   ```

## Website dashboard

The website (GitHub Pages) has a login page and a dashboard where server owners, bot owners and members with Discord Administrator permission can configure a server (including first-time setup), manage Scheduled QOTD, and change the same settings as `/config`: manager role, mention role, one shared QOTD channel, the optional Announcement Channel, bot language and the `@everyone` / `@here` options. The bot serves a small API for it (`dashboard_api.py`, same process, no extra dependencies). It is off unless `DISCORD_CLIENT_SECRET`, `DASHBOARD_SESSION_SECRET` and `DASHBOARD_PUBLIC_URL` are set.

How it works: the site sends people to `GET /auth/login`, Discord asks them to sign in (scopes `identify guilds`), the API redirects back to `dashboard.html` with a signed session token, and the page calls `/api/*` with `Authorization: Bearer <token>`. Cancelling on the Discord screen sends the person to the documentation. Access levels, matching the Discord commands:

| | Server owner / bot owner / Administrator | Members with the allowed role (moderators) |
|---|---|---|
| View settings | yes | yes (read-only) |
| Initial setup and change settings | yes | no |
| Maintenance and Lock controls | yes | no |
| Manage Scheduled QOTD | yes | no |
| Publish and edit QOTDs | yes | yes |
| Review suggestions (approve / reject) | yes | yes |
| View Leaderboard and Statistics | yes | yes |
| Read the activity and audit logs | yes | no (like `/logs`) |

The dashboard also checks the bot's permissions in each channel (View Channel, Send Messages, plus the two thread permissions). A channel where the bot cannot post is marked with a warning and the API refuses to save it. Everything done from the website is written to `/logs` and to the audit log, marked "web". The publishing logic lives in `qotd_service.py` and follows the same steps as `/qotd`, `/edit` and the `/suggestions` buttons.

Setup on the home server:

1. Discord Developer Portal -> your application -> OAuth2: copy the client secret into `DISCORD_CLIENT_SECRET`, and add `https://<your-api-hostname>/auth/callback` to *Redirects*.
2. `openssl rand -hex 32` -> `DASHBOARD_SESSION_SECRET`.
3. GitHub Pages is HTTPS, so the API must be HTTPS too. The easiest way without opening router ports is a Cloudflare Tunnel: create a tunnel in the Cloudflare Zero Trust dashboard, add a public hostname pointing to `http://qotd-bot:8080`, put the tunnel token into `CLOUDFLARE_TUNNEL_TOKEN` and the hostname into `DASHBOARD_PUBLIC_URL`, then run `docker compose --profile tunnel up -d`. (Any other reverse proxy with HTTPS works the same way; the container listens on `127.0.0.1:8080`.)
4. Check `https://<your-api-hostname>/health` returns `{"ok": true}`.

## Localization

The bot interface language is configured per server. `/setup` and `/config` support English, Russian, German, French and Italian; server-specific runtime responses and generated QOTDs follow that setting, with English as the fallback when a server language is unavailable.

Discord slash-command names and their static command/option descriptions are registered metadata, so those descriptions remain in English rather than changing dynamically per server.

User-facing text is stored in `locales/en.py`, `ru.py`, `de.py`, `fr.py` and `it.py` and accessed with `get_text(language, "key")`; do not hardcode text in commands. The German, French and Italian dictionaries currently inherit untranslated entries from English while the remaining translation pass is in progress. `tests/test_locales.py` checks key parity, placeholders, key usage and source-language boundaries.

Text stored in the database (for example log and audit `details`) is recorded as written at the time and is not translated when displayed.

## SQLite

The main application database uses `aiosqlite`. The audit subsystem also keeps a small durable SQLite spool (`*.audit-spool.sqlite3`) beside the main database: each audit event is committed there before the background worker copies it into the main audit table. The spool uses a persistent monotonically increasing ID and retries failed batches with backoff; it is not cleared until the main database accepts the batch. Spool initialization also retries until the worker starts, and the daily backup job backs up both the main database and pending audit spool. Keep the database and spool on persistent storage. The writer starts on gateway connect/ready and is restarted after reconnects. No bot can write while the process or host is offline, so deploy with Docker's `restart: unless-stopped` and monitor `/diagnostics`.


## Diagnostics and reliability

- `/diagnostics` (server owner or bot owner) checks bot readiness, selected channel permissions, thread permissions, SQLite integrity, backup integrity, and the durable audit worker/spool state.
- QOTD discussion thread IDs are stored after creation. Deleted discussion threads have their link cleared, are recorded in the audit log, and are eligible for recovery. On startup the bot reconnects to an existing thread or recreates a missing discussion thread when Discord permissions allow it.
- `/setup` requires `qotd_manager_role` on every invocation and configures one allowed manager role, an optional `ping_role` mention role, one shared QOTD channel, and an optional Announcement Channel. Other omitted options preserve the existing configuration; lock and maintenance flags are never reset by setup. The Dashboard exposes the same optional Announcement Channel setting and requires View Channel, Send Messages and Embed Links there.
- The server bot language is selected in `/setup` and defaults to English (`en`) when omitted. `/qotd`, `/suggest`, `/history`, `/leaderboard`, and `/reset` use that configured language automatically; these commands no longer expose separate language selectors.
- The Bot Owner can create global announcements from the website Admin Console. Quello publishes each announcement to every server with an Announcement Channel configured, stores the message references, and supports editing or deleting all successfully published copies from the console. Servers without the optional channel are skipped; a delivery failure on one server does not stop the others. Embed title or description is required; color, URL, image, thumbnail, author, footer and up to 25 extra fields are optional.
- `/config` (server owner or bot owner) shows the current configuration with an interactive editor: choose a single setting from the menu, change it with the role/channel/language picker or the Enable/Disable/Clear buttons, and press **Save changes**. Only the fields you changed are written, nothing is saved until you confirm, and the allowed manager role can be replaced but never cleared.
- `/suggest` lets members submit questions. Each member can have **one unreviewed suggestion** at a time: a second `/suggest` shows the waiting one with a **Delete my suggestion** button, and the slot is freed when a moderator approves or rejects it (or the author deletes it). Questions that are empty, too short (under 10 characters or a single word), a bare link or obvious filler are refused with a clear message.
- `/suggestions` opens the review queue for a QOTD manager: previous / next buttons page through every pending suggestion ("Suggestion 2 of 7"), **Approve** publishes it with the submitter credited, and **Reject** opens a form that requires a reason. The author receives a direct message with the decision (the reason on rejection, a link to the QOTD on approval); if their DMs are closed the reviewer is told, and nothing else is affected. The reason is also kept in the audit log and the database.
- `/me` shows personal participation, authored QOTDs and the current consecutive-day answer streak. `/question_week` shows the QOTD with the most unique participants over the last seven days.
- `/global_leaderboard` shows three global top-10 rankings across all servers sharing this Quello database: QOTD creators, QOTD responders and current consecutive-day streaks. The public `global-leaderboard.html` page reads the same statistics from the read-only `/public/global-leaderboard` endpoint; it does not require Discord sign-in.
- QOTD creation and editing share one message renderer, preserve the original formatting and suggestion credit, sanitize inline formatting/mentions, and validate the final rendered message against Discord's 2,000-character limit.
- Raw Discord message gateway events are used for QOTD answer edit/delete auditing, including messages that are not cached.
- SQLite backups can be created with `database.backup_database()`; the helper uses SQLite's online backup API and does not copy a live database file blindly.

## Development checks

Run locally:

```bash
python -m compileall -q .
python -m pip install pytest
python -m pytest -q
```

GitHub Actions runs compilation, Ruff correctness checks, database tests and dependency audits on pushes and pull requests.


## Automated maintenance

- The bot creates one SQLite backup per day in `BACKUP_DIR` (Docker defaults to the separate `/app/backups` volume) and retains the newest seven backups. To store backups outside Docker volumes, change the compose mount to a host bind mount such as `/srv/quello-backups:/app/backups`; then sync that directory off-host for disaster recovery. Backups use SQLite's online backup API, so WAL data is included consistently.
- `/diagnostics` also reports the latest backup, unlinked QOTD threads and the configured application version. Set `APP_VERSION` in the environment to override the default `Pre-Full Release v4.836.27.5.3` label.
- GitHub Actions runs compile checks, database tests and `pip-audit`; Dependabot checks Python packages and GitHub Actions weekly.
- Docker Compose checks the mounted SQLite database with `PRAGMA quick_check`. Keep `DATABASE=/app/data/qotd.db` in `.env` so the named `qotd-data` volume persists it across container recreation.

## Phone test package

The Android / Pydroid package is generated from this repository so the two never drift apart.
Only the launcher and its notes live in `phone/`; everything else is shared.

```bash
python tools/build_phone.py                    # writes dist/quello/ and dist/Quello-bot-phone.zip
python tools/build_phone.py --check PATH       # PATH = an existing phone folder or zip; lists files that differ
```

CI builds the package, compiles it and runs its tests on every push.


## Scheduled QOTD and Random QOTD (Groq)

- Set `GROQ_API_KEY` in `.env` to enable AI question generation. `GROQ_MODEL` defaults to `openai/gpt-oss-120b`.
- `/schedule_qotds` lets the server owner, a Discord Administrator, or the Bot Owner enable recurring AI-generated QOTDs, set the first publication time (`HH:MM`), IANA time zone, and interval (`1`, `6`, `12`, or `24` hours). The same settings are available in the Dashboard.
- The first publication is scheduled for the next occurrence of the configured local time; subsequent publications follow the selected interval.
- Generated questions use the server's primary Quello language. There is no separate language setting.
- `/random_qotd` uses the same Groq model and recent QOTD context to generate and publish one question immediately. It follows the normal QOTD manager role / Bot Owner / Server Owner permissions, channel selection, lock and maintenance checks.
- Scheduled generation and publication failures are retried every five minutes for up to one hour. After the retry window, the server owner receives an English DM if Discord permits delivery.
- Recent QOTD questions are sent as prompt context to reduce duplicates. A generated scheduled question is stored temporarily in SQLite and reused across publication retries.
- The scheduler stores the interval, next run time, and retry state in the existing SQLite database. Existing daily schedules migrate to a 24-hour interval.

## Website initial setup and server insights

- Discord OAuth now requests `identify` and `guilds` so the Dashboard can list servers where the signed-in user is the owner or has Administrator permission. The API still limits the list to servers where Quello is installed.
- An unconfigured server can be set up from the Dashboard. The required manager role must be selected before the initial configuration can be saved. `/setup` remains available in Discord and now also accepts members with Administrator permission.
- Dashboard tabs include server-scoped Scheduled QOTD, Leaderboard and Statistics.

## Admin Console access and global operations

- The configured `BOT_OWNER_ID` remains the independent global Bot Owner identity. Four roles may use the Admin Console: the Bot Owner, the verified Developer Team Owner, and accepted Developer Team members with the `Admin` or `Developer` role. `Read-only` members, pending invitations and users outside the team receive no access.
- All four roles get the same areas: System Overview, Announcements (create, edit and delete), Owner Actions (Technical Work Mode and Dashboard sessions) and Developer Actions (runtime status and diagnostics). Every `/api/creator/*` endpoint is checked server-side with `_require_console_access`.
- Developer Team membership is checked against the bot's Discord application information, not a client-side role flag. If the team lookup fails, team-based privileges are denied. Team role results are cached briefly (15 seconds). Disnake's `TeamMember` is itself a user object, so its ID is `member.id` (there is no `member.user`); `core/developer_authorization.py` accepts both shapes. Startup diagnostics log how many owner/admin/developer IDs were resolved, so a mapping problem is visible in the log.
- Technical Work Mode is persisted in SQLite and survives restarts. While it is on, ordinary slash commands, the Dashboard API and scheduled QOTD publication are paused on every server; the four console roles are exempt and can switch it off. `PATCH /api/creator/technical-work` accepts `{"enabled": true, "reason": "...", "duration_minutes": 60}` (1 minute to 7 days; `ends_at` as a Unix timestamp is still accepted). `GET /api/me` includes the public `technical_work` state, and the Dashboard shows a localized notice when it receives the `technical_work` error.

## Server join notifications

When Quello joins a server, it attempts to read the matching `bot_add` audit-log entry to identify the inviter, sends setup instructions to the inviter and server owner, and sends a server-join notification to the Quello Bot Owner (without duplicate DMs when recipients overlap). The website invite URL requests Discord **View Audit Log** permission for this purpose. If the permission is removed, Quello can still notify the server owner but may not be able to identify the inviter.


## Scheduled QOTD (Dashboard)
- Server owners, Discord Administrators and bot owners can enable or disable recurring AI-generated QOTDs in the website Dashboard, set the first local publication time and IANA time zone, and choose every 1, 6, 12 or 24 hours.
- The generated question uses the server's configured bot language (English, Russian, German, French or Italian). Recent QOTD question text is sent to Groq as duplicate-avoidance context.
- A generated question is stored as pending in SQLite before publication, so publication retries and process restarts reuse the same question instead of consuming another generation request.
- Generation and publication failures are retried every five minutes for up to one hour; after the retry window the server owner is notified by DM in English.
- Dashboard endpoints: `GET/PATCH /api/guilds/{guild_id}/schedule`, `GET /leaderboard`, and `GET /statistics` under the guild API prefix. Schedule changes require owner-level access; leaderboard and statistics allow view-level access.

- `/schedule_config` opens an interactive editor for Scheduled QOTD: enable/disable, first publication time, repeat interval, and IANA timezone. Changes are staged until saved.


## Discord Developer Team diagnostics (November 20, 2026)

- On startup, Quello calls Disnake `Client.application_info()` and reads the application's `AppInfo.team` metadata when a Developer Team is configured.
- The diagnostic summarizes the team owner match against the existing `BOT_OWNER_ID`, accepted members, pending invitations, and accepted member role counts (`admin`, `developer`, `read_only`).
- Individual member IDs and names are not logged or stored. Only aggregate counts and verification status are logged.
- This is a diagnostic-only phase: it does not grant Developer Team members access to the Admin Console or change command/API permissions.
- `BOT_OWNER_ID` remains in `config.py` and remains the existing source of Bot Owner authorization. OAuth2 and Dashboard authorization are unchanged.
- If Discord application information cannot be retrieved, the bot continues starting and existing `BOT_OWNER_ID` checks remain unchanged.


## QOTD prompt, Admin Console roles and Technical Work Mode (November 21, 2026)

- The AI question prompt (`qotd_ai_prompt` in `locales/ru.py` and `locales/en.py`) was replaced with the new QOTD author prompt. The Russian text matches the approved Word document; the English text is a faithful translation. Both keep the `{recent}` placeholder for duplicate-avoidance context and ask for exactly one question in the server's language. Scheduled QOTD, `/random_qotd` and the Dashboard random button all call `generate_question`, so there is one prompt and one code path.
- `qotd_validation.py` cleans and validates the reply: quotes, numbering and "Question:" labels are stripped; a question mark is no longer required (the prompt allows debatable statements); multi-paragraph replies, wrong-language replies and exact, substring or near-duplicates of recent questions are rejected. `generate_question` asks again up to three times for such replies before failing; HTTP/provider errors still use the existing retry window.
- Admin Console: Bot Owner, Team Owner, Admin and Developer now share System Overview, Announcements, Owner Actions and Developer Actions. Fixed Admin/Developer detection ("Admin access is not available for this account"): the role map read `member.user.id`, which disnake's `TeamMember` does not have.
- Technical Work Mode fixes: console roles are no longer locked out of the API or the bot's commands, the console offers duration presets instead of a raw Unix timestamp, shows the remaining time, and the Owner Actions panel still loads when the session list fails.


## Admin Panel, Developer Team list, QOTD delete, session fixes (November 21, 2026, later)

- The Admin Console is renamed **Admin Panel** (Админ панель, Admin-Panel, panneau d’administration, pannello di amministrazione) in user-facing text. Code paths such as `/api/creator/*` keep their names.
- `GET /api/creator/team` returns the Discord Developer Team from the application info: `{"members": [{"id", "name", "role", "status"}], "team": true}`. `role` is `owner`, `admin`, `developer` or `read_only`; `status` is `accepted` or `invited` (pending acceptance). Available to the four console roles only, cached for 15 seconds, nothing is stored.
- `DELETE /api/creator/sessions` now accepts `{"session_id": "..."}` or `{"user_id": "..."}` (ends all sessions of that user). Ending is idempotent (an already ended session returns `{"revoked": false, "ended": 0}` instead of 404), `GET` marks the caller's own session with `current: true`, and ended/expired rows are purged on every sign-in. The Admin Panel groups sessions per user and uses an in-page two-step confirmation instead of `window.confirm()`, which some browsers suppress.
- `DELETE /api/guilds/{guild_id}/qotds/{qotd_id}` (server owner, Administrator or the allowed role) deletes a QOTD like `/delete`: the Discord message is removed (an already missing message counts as removed), then the row and its counted answers. If Discord refuses, the row is still removed and the response has `deleted.discord_message_deleted: false` so the Dashboard can tell the user to delete the message manually. The action is written to the QOTD log and the audit log.


## Early Access v2.534.9.1 work-in-progress notes (November 22, 2026)

- The default `APP_VERSION` is `Early Access v2.534.9.1`.
- `/qotd` selects the server-configured QOTD channel automatically; if none is configured, it falls back to the command channel.
- `/setup` exposes `qotd_manager_role` and `ping_role` as role option names.
- `/help` includes a Dashboard link.
- German, French and Italian bot dictionaries contain translated text for at least 96% of the 312 interface keys. Remaining shared values are product acronyms, standard status labels, and formatting labels.
- The common AI author prompt remains in English as its source text, but `qotd_prompt.py` now applies the correct German, French or Italian output instruction before generation. Scheduled QOTD, `/random_qotd` and the Dashboard continue to use the same generation path.
- Locale placeholder parity, translation coverage and output-language prompt checks are included. The full test suite still requires the pinned `disnake` and `aiosqlite` dependencies; they are not installed in the current offline validation environment.

### Counter reset semantics

QOTDs are numbered separately for each language: the first English question and the first Russian question of a server are both `#1`. The Dashboard counter reset (and `/reset`) resets the counters of all languages on that server, so the next QOTD in every language starts again at `#1`; existing QOTD database records, history, answer records and published Discord messages are retained. Number labels can therefore repeat across languages and across separate counter-reset periods. The startup migration converts the former unique `(guild_id, language, qotd_number)` index to a non-unique index; QOTDs remain uniquely addressable by their database ID. Normal Logs can be cleared independently; Audit Logs are never deleted by that action.


### Counter reset migration follow-up (November 22, 2026)

- Startup now converts the legacy unique QOTD number index to a non-unique lookup index. This allows the intended counter reset behavior (`#1` can be reused) without deleting historical QOTDs, published message references or answers. Each QOTD remains uniquely identified by its database ID.
- Added regression coverage for fresh databases, legacy unique-index migration, repeated numbering after reset, and separation of Global Logs from Global Audit Logs.


## Global Leaderboard implementation (November 24, 2026)
- Added `/global_leaderboard` with independent global top-10 rankings for QOTD creators, responders and current answer streaks.
- Aggregation uses the existing `qotd` and `qotd_answers` tables across all servers sharing the same SQLite database; no new database or migration is required.
- Current streaks are based on actual answer-record dates (UTC), and an activity streak remains current when the latest answer was yesterday.
- Added a public read-only `/public/global-leaderboard` API route and a five-language `global-leaderboard.html` page. The endpoint caches Discord display names and avatars and does not require a Dashboard session.
- Updated the privacy disclosure for the visible global rankings.

## Question Categories implementation (November 24, 2026)
- Added server-specific QOTD categories managed with `/qotd_category` (`list`, `create`, `delete`). Category names are unique per server and limited to 40 characters; each server can create up to 24 categories so all of them fit the Discord schedule editor.
- `/qotd` accepts an optional `category` to label a manually created QOTD.
- `/random_qotd` accepts an optional category; when omitted and categories exist, Quello chooses one at random and asks the AI to generate a question that fits it.
- Existing Scheduled QOTD settings now support an optional category through `/schedule_qotds` and the `/schedule_config` editor. The category survives restarts and is cleared safely if it is deleted.
- QOTD category assignments are saved in the existing SQLite database and shown by `/info`. Deleting a category does not delete its QOTDs or answers.
- Category controls and help text are localized in English, Russian, German, French and Italian. No preset category list was added; each server creates the categories it wants.

## Achievements System implementation (November 24, 2026)
- Added the free built-in achievement catalogue with the approved Participation, Consistency / Streaks, Special and Milestones categories and five rarity levels.
- Added `/achievements`, `/my_achievements`, `/achievement_info`, `/achievement_leaderboard` and `/achievement_settings`.
- Progress is derived from unique `qotd_answers` records and UTC calendar-day streaks. Repeated messages in one QOTD do not increase answer progress; unlocks use a unique `(guild_id, user_id, achievement_key)` constraint.
- Existing participation history is reconciled when a member opens their achievements or the server leaderboard, so earlier activity can count toward eligible built-in achievements.
- Server administrators can enable or disable achievement categories. Members can independently enable or disable achievement-unlock DMs. Existing unlocked achievements are not revoked when a category is disabled.
- Special achievements (Early Bird, Quick Thinker, Explorer and Night Owl) are present in the catalogue but are not awarded yet: their exact timing/category thresholds were not specified, so no arbitrary unlock rules were invented.
- User-created achievements remain Premium-only and are not included.


## Feedback Center (November 24, 2026)

The Dashboard includes an authenticated Feedback Center for feature ideas, bug reports, questions and other feedback. Users can create submissions, follow status changes and reply in the discussion thread. Quello team members with Admin Panel access can review all submissions, reply and update statuses (New, Under review, Planned, In progress, Completed or Declined). Submissions are private to their author and authorized team members.

