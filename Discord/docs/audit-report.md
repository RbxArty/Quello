# Documentation Audit Report (TZ 23.6)

Date: 2026-12-13 · Compared against: bot code (29 slash commands), dashboard_api.py routes, the website repository.

## Created
- docs/bot.md — all 29 slash commands, parameters, permissions, daily limit + bypasses, inactivity auto-leave, achievements, force-leave.
- docs/website.md — every page incl. new Unified Profile, Server Portal, Analytics; auth, caching, localization.
- docs/api.md — all endpoints with methods, auth, parameters, errors, rate limits, caching behavior.
- docs/admin.md — installation, configuration, database/migrations, admin access, logs, backups, updates, troubleshooting.

## Updated
- Privacy Policy (all 5 languages): removed false claims «message text is not stored» (answer texts ARE stored for the private archive since the answer-archive feature); added the section «Profiles, portals and analytics» (unified profile, 9 privacy toggles with server-side enforcement and instant cache invalidation, leaderboard opt-out, Server Portal + Discovery rules, aggregate-only analytics). Updated date: 2026-12-13.
- Terms of Service (all 5 languages): added the section «Unified profiles, portals and analytics» (profile creation via OAuth2, owner-controlled portal/discovery, aggregate analytics, user responsibility for submitted content, private-by-default answer archive).

## Fixed
- The privacy cards «Message text isn't stored» (all languages) contradicted the actual behavior — replaced with «Answers stay private».

## Outdated / removed
- The TZ §19 items (Creator Console rename, labs removal) were verified as ALREADY implemented in the current code — no changes required.

## Missing (planned, not documented as ready)
- «Collection» profile section — placeholder per TZ 4.4 (no fake items); will be documented when implemented.
- Server Portal analytics graphs — the portal currently shows numeric statistics; charts are planned.
