# Quello Website — Documentation

URL: https://rbxarty.github.io/Quello/ · Source of truth: the GitHub repository (main). Vanilla JS, no frameworks, no innerHTML (DOM-only rendering). Locales: en / ru / de / fr / it.

## Pages
- `index.html` — landing: features, Command Explorer, Playground, Changelog (first 3 entries, «Show all updates» expands the rest).
- `login.html` — Discord OAuth2 sign-in.
- `dashboard.html` — server management: setup wizard, settings, QOTD editor, suggestions, schedule, statistics, logs/audit, force-leave.
- `server-discovery.html` — public directory + owner management of listings and the Server Portal.
- `server-portal.html?g=SERVER_ID` — public per-server page (statistics, leaderboard, question archive, achievements, invite). Available only while the owner keeps it enabled.
- `profile.html` — Unified Profile: overview, statistics, achievements, Activity (30-day chart), personal Answer archive (paged), Profile privacy card (visible only to the owner).
- `achievements.html` — the achievement catalogue, rarity-ordered.
- `global-leaderboard*.html` — rankings (answers / creators / streaks).
- `feedback.html` — Feedback Center.
- `about.html`, `character.html` — About the Creator.
- `terms.html`, `privacy.html` — legal documents (effective/updated dates, per-language content).
- `analytics.html` — Global Analytics: totals, DAU/WAU/MAU, growth charts, period filters + custom range.

## Authentication
Discord OAuth2 (server-side exchange; the token never reaches the frontend as a secret — the site stores only its own session token). The session token is used as `Bearer` for `/api/*` endpoints.

## Caching and versions
Every shared asset link carries a version query (`style.css?v=10`); bump it on every page when shipping changes.

## Localization
Per-page copy dictionaries + shared i18n in `auth-common.js`; the language choice lives in `localStorage` (`quello-site-language-v2`) and is applied on load.
