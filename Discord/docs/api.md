# Quello API — Documentation

Base URL: https://qotd.xipho.ru · Auth: `Authorization: Bearer <session token>` for `/api/*`; `POST/PUT/PATCH` bodies are JSON.

## Public (no auth)
- `GET /health` — status, version, uptime, gateway latency.
- `GET /public/global-leaderboard` — cross-server rankings.
- `GET /public/creator` — creator profile.
- `GET /public/achievements/catalog` — the achievement catalogue in all languages.
- `GET /assets/achievements/{filename}` — banner images (locked/unlocked).
- `GET /public/server-discovery?category=&q=` — the public directory (only servers with an enabled portal).
- `GET /public/server-portal/{guild_id}` — public portal payload: name, icon, banner, description, member count, Quello user count, statistics, leaderboard (privacy-aware), question archive, achievements, invite. 404 while disabled. Cached 60 s; cache is invalidated by any settings/privacy change.
- `GET /public/analytics?period=24h|7d|30d|90d|12m|all` — aggregate ecosystem stats (totals, DAU/WAU/MAU, growth series, achievements). `period=custom&from=YYYY-MM-DD&to=YYYY-MM-DD` is supported. Aggregates only.
- `GET /public/profile/{user_id}` — public profile payload filtered by the owner's privacy settings.

## Session
- `GET /auth/login`, `GET /auth/callback` — OAuth2 flow.
- `GET /api/me` — current user (id, name, avatar, access roles).
- `GET /api/me/sessions`, `DELETE /api/me/sessions` — session management.

## Profile (private, Bearer)
- `GET /api/profile` — own profile (stats + achievements).
- `GET /api/profile/achievements` — global achievement progress.
- `GET /api/profile/answers?page=&per_page=` — the answer archive (question, answer text, date, server, link). Private by default.
- `GET /api/profile/activity?days=` — totals, current/max streak, active days, daily series.
- `GET|PATCH /api/profile/privacy` — 9 flags: `is_public`, `show_answers`, `show_questions`, `show_achievements`, `show_identity`, `show_avatar_banner`, `show_stats`, `show_activity`, `leaderboard_opt_out`. PATCH accepts a partial body; saving invalidates the public caches immediately.

## Guild (Bearer + permission checks)
- `GET /api/guilds` — manageable servers.
- `GET /api/guilds/{id}` — settings/state snapshot.
- `GET|PATCH /api/guilds/{id}/config` — server settings (validated server-side).
- `GET /api/guilds/{id}/qotds`, `POST /api/guilds/{id}/qotds`, `PATCH|DELETE /api/guilds/{id}/qotds/{qotd_id}`, `POST /api/guilds/{id}/qotds/random` — QOTD management (author = the acting user).
- `GET /api/guilds/{id}/schedule`, `PATCH ...` — scheduled QOTD (author = Quello Bot on publication).
- `GET /api/guilds/{id}/suggestions`, `POST .../{sid}/approve|reject`.
- `GET /api/guilds/{id}/statistics|leaderboard|logs|audit`, `POST /api/guilds/{id}/counter/reset|logs/reset`.
- `GET|PATCH /api/guilds/{id}/portal` — Server Portal settings (owner/admin): `enabled`, `description`, `show_statistics`, `show_leaderboard`, `show_archive`, `show_achievements`, `show_invite`, `allow_indexing`.

## Server Discovery (Bearer, owner)
- `GET|POST /api/server-discovery` — manage listings. Enabling requires an invite AND an enabled portal.

## Creator (Bot Owner only)
- `/api/creator/overview|servers|sessions|team|technical-work|diagnostics|developer/overview|global-logs|global-audit|announcements|force-leave`.

## Errors and limits
Errors: JSON `{"error": {"code", "message"}}` with proper HTTP status (400 invalid input, 401 unauthenticated, 403 forbidden, 404 not found/private, 429 rate-limited). Mutation endpoints are rate-limited per user. All IDs are strings in JSON (Discord snowflakes exceed 2^53).
