# AGENTS.md

Quello is a Discord QOTD bot built on disnake's `InteractionBot`. One Python process runs the bot,
an aiohttp dashboard API (`dashboard_api.py`) and a scheduler, all backed by one SQLite database
(aiosqlite). The website/dashboard frontend lives in a separate repository and is not part of this one.

## Required workflow

These are hard requirements for every change, however small.

### Clean architecture

Keep the existing layers and let dependencies point one way: handlers call services or `database.py`,
and no module imports `bot.py` (objects such as `bot`, `guild` or a channel are passed in as
arguments).

- **Handlers stay thin.** A command in `commands/*.py` reads its options, checks permission
  (`permissions.py` holds the shared predicates), calls a service or `database.py` function and
  replies with `get_text`. An API handler in `dashboard_api.py` parses the request, authorizes, calls
  the same kind of function and shapes the response. Business rules belong in neither, and
  `commands/` contains no SQL.
- **Business rules live in service and helper modules** such as `qotd_service.py`,
  `achievement_service.py`, `scheduled_qotd.py`, `suggestion_rules.py` and `qotd_validation.py`.
  Put new rules in the module that already owns that area, or in a new module beside them, never in
  `bot.py` or in a handler.
- **One flow, one implementation.** Anything reachable from both Discord and the website (publishing,
  editing, reviewing, scheduling, leaving a server) is written once and called from both, as
  `generate_question` and `announce_and_leave` are. Do not copy a flow between a command and an API
  handler.
- **Data access and text have one home.** New queries on the core tables go in `database.py` (new
  tables and columns follow the startup migration pattern under Schema), authorization predicates go
  in `permissions.py`, and user-facing text goes in `locales/`.

### Unit tests are mandatory

- Every new feature, bug fix or behaviour change ships with unit tests in `tests/`. A bug fix gets a
  regression test that fails without the fix.
- Cover the normal path and the important failure paths (permission denied, invalid input, Discord or
  database error).
- Test services and helpers directly: no Discord connection, no HTTP server, no real database file,
  and no import of `bot.py`.
- If the change touches something pinned by `tests/test_locales.py` or `tests/test_static.py`, update
  those tests in the same change.

### Run the checks before finishing

Before reporting a task as complete, run the full checks from Commands (`python -m compileall -q .`
and `python -m pytest -q`), not only the new test file. The task is done only when the new and
changed tests pass and the full run has no failures beyond those that also fail on the unchanged
code. Compare the failed test names, not just the count. Do not make a test pass by deleting or
weakening it; if the tested behaviour was removed on purpose, change the test in the same change. If
the suite could not be run, say so explicitly and report the change as unverified. Quote the real
pass and fail numbers in the final summary.

## Commands

```bash
pip install -r requirements.txt pytest     # pytest is not in requirements.txt
python -m compileall -q .
python -m pytest -q
python -m pytest -q tests/test_locales.py                       # one file
python -m pytest -q tests/test_locales.py::test_no_unused_keys  # one test
```

There is no linter, formatter or type-checker config in the repo.

- `python bot.py` reads configuration from real environment variables only. Nothing loads `.env`;
  that file is consumed only by `docker compose` (`env_file`).
- `bot.py` calls `bot.run(TOKEN)` at module level and raises without `DISCORD_TOKEN`, so never
  import it from tests or tools.
- Two env templates exist and differ: `.env.example` (the template the README says to copy) and
  `env.example` (additionally documents `LLM_API_URL` and `LLM_MAX_TOKENS`).

## Rules the tests enforce

- Every non-test `.py` file must have `# Copyright (c) 2026 Quello. All rights reserved.` as its
  first line.
- No Cyrillic characters outside `locales/`, comments included.
- No references to undefined global names (a `symtable` scan), so a missing import is a test failure.
- `tests/test_static.py` asserts exact source strings in named files (for example
  `setup_categories(bot)` in `bot.py`). Renaming or reformatting those lines fails the tests even
  when behaviour is unchanged; update the test together with the code.

## Architecture

- **`bot.py`** is the entrypoint. It registers a global slash-command check (`require_setup`), the
  event handlers and every command module. `SETUP_EXEMPT_COMMANDS` lists the commands that work on
  a server that has not run `/setup`.
- **`commands/`**: each command module exposes `setup_commands(bot)`, except `force_leave.py`
  (`setup_force_leave`). `bot.py` imports and calls each one by hand; there is no extension
  auto-loading. A new command needs the module, an import in `bot.py` and a `setup_*(bot)` call.
  `commands/site_links.py` is a shared helper for website link buttons, not a command.
- **`dashboard_api.py`** runs the aiohttp API inside the bot process (`start_dashboard`, called from
  `on_ready`). It stays off unless `DISCORD_CLIENT_SECRET`, `DASHBOARD_SESSION_SECRET` and
  `DASHBOARD_PUBLIC_URL` are set. Admin Panel routes under `/api/creator/*` are guarded by
  `_require_console_access` or `_require_bot_owner`; guild routes get their access level from
  `_guild_for(request, "owner" | "view")`.
- **Authorization**: `permissions.py` holds the Discord-side rules (bot owner, server owner, allowed
  manager role, Administrator). `core/developer_authorization.py` resolves Discord Developer Team
  roles for the Admin Panel; the root-level `developer_authorization.py` is only a re-export shim.
- **`scheduled_qotd.py`** holds the scheduler and `generate_question`, the single AI generation path
  used by Scheduled QOTD, `/random_qotd` and the Dashboard. It calls an OpenAI-compatible endpoint
  whose default (`LLM_API_URL`) is polza.ai, not Groq, so `GROQ_API_KEY` must belong to the
  configured provider.
- **Schema**: there is no migration framework. Startup runs `CREATE TABLE IF NOT EXISTS` plus
  `ALTER TABLE ... ADD COLUMN` guarded by `PRAGMA table_info` checks, in `database.py`
  (`init_database`), `scheduled_qotd.py` (`init_schedule_storage`), `achievement_service.py`
  (`init_achievement_storage`) and `audit.py` (spool). `dashboard_api.py` creates its own tables
  lazily in `_ensure_*_storage` functions.

## Localization

- User-facing text belongs in `locales/{en,ru,de,fr,it}.py` (`TEXTS` dicts) and is read with
  `get_text(language, "key", **kwargs)` from `locales`. Do not hardcode user-facing strings in
  commands. Slash-command names and descriptions are registered metadata and stay in English.
- `tests/test_locales.py` requires all five files to have identical key sets and format
  placeholders, no duplicate keys, no unused keys (each key must appear as a string literal in
  non-locale source, apart from the prefixes `action_`, `counter_reset_`, `language_`,
  `setup_language_`), every literal `get_text` key to be passed all its placeholders, and at least
  90% of the German, French and Italian values to differ from English.

## Generated assets and Docker

- `assets/achievements/*.png` are produced by `python tools/generate_achievement_banners.py`, which
  needs Pillow (not in `requirements.txt`). The script keeps its own `ACHIEVEMENTS` list that is
  synced by hand with `achievement_catalog.py`, so a new achievement must be added to both and the
  banners regenerated.
- The `Dockerfile` copies an explicit list: root `*.py`, `commands/`, `locales/`, `core/` and
  `assets/`. A new top-level package or data directory is missing from the image until it is added
  there.

## README caveats

The README describes GitHub Actions CI (compile, Ruff, `pip-audit`) and a phone package
(`tools/build_phone.py`, `phone/`). Neither exists in this repository; rely on the code and tests.
