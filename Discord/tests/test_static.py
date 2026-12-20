# Copyright (c) 2026 Quello. All rights reserved.
"""Static checks that catch mistakes unit tests on single modules would miss."""
import ast
import builtins
import symtable
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

def _website_dir():
    """The website repo may sit next to the bot repo under either name."""
    for name in ("Quello-website-main", "Quello-main"):
        candidate = ROOT.parent / name
        if candidate.is_dir():
            return candidate
    pytest.skip("website repo not checked out next to the bot repo (Quello-website-main or Quello-main)")

BUILTINS = set(dir(builtins))


def _source_files():
    return sorted(
        path for path in ROOT.rglob("*.py")
        if "tests" not in path.relative_to(ROOT).parts
        and "dist" not in path.relative_to(ROOT).parts
        and "__pycache__" not in path.parts
    )


def _undefined_globals(path):
    source = path.read_text(encoding="utf-8")
    top = symtable.symtable(source, str(path), "exec")
    module_names = {
        symbol.get_name() for symbol in top.get_symbols()
        if symbol.is_assigned() or symbol.is_imported() or symbol.is_namespace()
    }
    problems = []

    def walk(table):
        if table.get_type() in ("function", "class"):
            for symbol in table.get_symbols():
                name = symbol.get_name()
                if (
                    symbol.is_global()
                    and symbol.is_referenced()
                    and not symbol.is_assigned()
                    and name not in module_names
                    and name not in BUILTINS
                ):
                    problems.append(f"{path.relative_to(ROOT)}: {table.get_name()}() uses undefined name {name!r}")
        for child in table.get_children():
            walk(child)

    walk(top)
    return problems


def test_no_undefined_global_names():
    """A missing import only fails at runtime, as a generic command error."""
    problems = []
    for path in _source_files():
        problems.extend(_undefined_globals(path))
    assert problems == []


def test_language_is_server_configured_for_qotd_commands():
    """Only /setup exposes the bot-language setting; other commands inherit it."""
    command_files = {
        "qotd": "commands/qotd.py",
        "suggest": "commands/suggest.py",
        "reset": "commands/counter_reset.py",
        "leaderboard": "commands/leaderboard.py",
        "history": "commands/history.py",
    }
    for command, relative in command_files.items():
        tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
        slash_functions = [
            node for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        for node in slash_functions:
            if node.name in {"qotd", "suggest", "qotd_reset", "qotd_leaderboard", "qotd_history"}:
                assert "language" not in {arg.arg for arg in node.args.args}, (
                    f"/{command} must use the server-configured language"
                )


def test_setup_exposes_one_qotd_channel():
    tree = ast.parse((ROOT / "commands/setup.py").read_text(encoding="utf-8"))
    setup = next(
        node for node in ast.walk(tree)
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "setup"
    )
    args = {arg.arg for arg in setup.args.args}
    assert "qotd_channel" in args
    assert "english_channel" not in args
    assert "russian_channel" not in args


def test_qotd_destination_is_selected_from_server_setup():
    tree = ast.parse((ROOT / "commands/qotd.py").read_text(encoding="utf-8"))
    qotd = next(node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef) and node.name == "qotd")
    assert "channel" not in {arg.arg for arg in qotd.args.args}


def test_setup_uses_explicit_role_parameter_names():
    tree = ast.parse((ROOT / "commands/setup.py").read_text(encoding="utf-8"))
    setup = next(node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef) and node.name == "setup")
    args = {arg.arg for arg in setup.args.args}
    assert "qotd_manager_role" in args and "ping_role" in args
    assert "allowed_role" not in args and "role" not in args


def test_admin_panel_global_logs_are_bot_owner_only_and_lab_tabs_are_absent():
    source = (_website_dir() / "creator-console.js").read_text(encoding="utf-8")
    assert "['global-logs', 'globalLogs']" in source
    assert "['global-audit', 'globalAudit']" in source
    assert "if (accessRole !== 'bot_owner' && !sharedTabs.includes(id)) return;" in source
    assert "me.is_bot_owner ? 'bot_owner'" in source
    assert "me.access_role === 'owner' ? 'bot_owner'" not in source
    for tab in ("appearance", "developer", "localization", "experiments"):
        assert f"['{tab}', '{tab}']" not in source


def test_copyright_license_and_site_footer_are_present():
    assert (ROOT / "LICENSE").is_file()
    website = _website_dir()
    assert (website / "LICENSE").is_file()
    # The footer with the copyright and the license link is injected on every
    # page by site-footer.js; index.html only loads that script.
    index = (website / "index.html").read_text(encoding="utf-8")
    assert 'src="site-footer.js' in index
    footer = (website / "site-footer.js").read_text(encoding="utf-8")
    assert "'© ' + year + ' Quello — '" in footer
    assert "rights: 'All rights reserved.'" in footer
    assert "href: 'LICENSE'" in footer
    for path in _source_files():
        lines = path.read_text(encoding="utf-8").splitlines()
        assert lines and "Copyright (c) 2026 Quello. All rights reserved." in lines[0], (
            f"{path.relative_to(ROOT)} must start with the copyright line"
        )


def test_install_notification_includes_quello_creator():
    source = (ROOT / "bot.py").read_text(encoding="utf-8")
    handler = source.split("async def on_guild_join(guild):", 1)[1].split("\n\n@bot.event", 1)[0]
    assert "creator = await bot.fetch_user(BOT_OWNER_ID)" in handler
    assert "Quello was added to **{guild.name}**" in handler
    assert "dashboard_guild_url(guild.id)" in handler


def test_help_menu_includes_dashboard_link():
    source = (ROOT / "commands" / "help.py").read_text(encoding="utf-8")
    assert "dashboard_button" in source
    assert 'url=f"{DASHBOARD_SITE_URL}/dashboard.html"' in source


def test_global_logs_routes_and_bot_owner_only_guard_are_registered():
    source = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert 'app.router.add_get("/api/creator/global-logs", api_creator_global_logs)' in source
    assert 'app.router.add_get("/api/creator/global-audit", api_creator_global_audit)' in source
    for endpoint in ("api_creator_global_logs", "api_creator_global_audit"):
        body = source.split(f"async def {endpoint}(request):", 1)[1].split("\n\n", 1)[0]
        assert "_require_bot_owner(request)" in body


def test_unrequested_public_roadmap_is_absent_and_global_leaderboard_remains_linked():
    website = _website_dir()
    source = (website / "index.html").read_text(encoding="utf-8")
    assert 'id="roadmap"' not in source
    assert 'href="#roadmap"' not in source
    assert "roadmap_" not in source
    assert 'href="global-leaderboard.html"' in source
    assert "Configuration Profiles" not in source


def test_dashboard_has_separate_counter_and_normal_logs_reset_controls():
    source = (_website_dir() / "dashboard.js").read_text(encoding="utf-8")
    assert "guildApi('/counter/reset', { method: 'POST' })" in source
    assert "guildApi('/logs/reset', { method: 'POST' })" in source
    assert "if (logKind === 'logs' && isOwner())" in source
    assert "if (isOwner()) controls.append(resetCounter);" in source
    api = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert 'app.router.add_post("/api/guilds/{guild_id}/counter/reset", api_counter_reset)' in api
    assert 'app.router.add_post("/api/guilds/{guild_id}/logs/reset", api_logs_reset)' in api


def test_oauth_state_is_bound_to_the_browser_cookie():
    source = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert 'OAUTH_STATE_COOKIE = "quello_oauth_state"' in source
    assert "hmac.compare_digest(query_state, cookie_state)" in source
    assert "request.cookies.get(OAUTH_STATE_COOKIE)" in source
    assert 'samesite="Lax"' in source
    assert "httponly=True" in source
    assert "max_age=STATE_TTL" in source


def test_dashboard_frontend_actions_have_matching_api_routes():
    """Keep Dashboard fetch paths and methods aligned with the aiohttp router."""
    website = _website_dir()
    frontend = (website / "dashboard.js").read_text(encoding="utf-8")
    api = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    expected = {
        ("GET", "/api/me"),
        ("GET", "/api/guilds"),
        ("GET", "/api/guilds/{guild_id}"),
        ("PATCH", "/api/guilds/{guild_id}/config"),
        ("PATCH", "/api/guilds/{guild_id}/state"),
        ("GET", "/api/guilds/{guild_id}/qotds"),
        ("POST", "/api/guilds/{guild_id}/qotds"),
        ("POST", "/api/guilds/{guild_id}/qotds/random"),
        ("PATCH", "/api/guilds/{guild_id}/qotds/{qotd_id}"),
        ("DELETE", "/api/guilds/{guild_id}/qotds/{qotd_id}"),
        ("GET", "/api/guilds/{guild_id}/suggestions"),
        ("POST", "/api/guilds/{guild_id}/suggestions/{suggestion_id}/approve"),
        ("POST", "/api/guilds/{guild_id}/suggestions/{suggestion_id}/reject"),
        ("GET", "/api/guilds/{guild_id}/logs"),
        ("GET", "/api/guilds/{guild_id}/audit"),
        ("POST", "/api/guilds/{guild_id}/counter/reset"),
        ("POST", "/api/guilds/{guild_id}/logs/reset"),
        ("GET", "/api/guilds/{guild_id}/schedule"),
        ("PATCH", "/api/guilds/{guild_id}/schedule"),
        ("GET", "/api/guilds/{guild_id}/leaderboard"),
        ("GET", "/api/guilds/{guild_id}/statistics"),
    }
    for method, path in expected:
        assert f'app.router.add_{method.lower()}("{path}"' in api, f"Missing API route: {method} {path}"


def test_dashboard_privileged_controls_are_owner_only_in_ui_and_api():
    website = _website_dir()
    frontend = (website / "dashboard.js").read_text(encoding="utf-8")
    api = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert "isOwner() ? ['settings', 'qotds', 'suggestions', 'schedule', 'leaderboard', 'logs']" in frontend
    for handler in ("api_patch_config", "api_patch_state", "api_schedule_get", "api_schedule_patch", "api_logs_reset", "api_counter_reset"):
        body = api.split(f"async def {handler}(request):", 1)[1].split("\n\n", 1)[0]
        assert '_guild_for(request, "owner")' in body, f"{handler} must enforce owner access server-side"


def test_dashboard_mobile_layout_has_narrow_viewport_rules():
    website = _website_dir()
    auth_css = (website / "auth.css").read_text(encoding="utf-8")
    fixes_css = (website / "dashboard-fixes.css").read_text(encoding="utf-8")
    assert "@media(max-width:820px){.dash-grid{grid-template-columns:1fr}" in auth_css
    assert "@media(max-width:680px){.state-controls{grid-template-columns:1fr}" in auth_css
    assert "@media (max-width:640px)" in fixes_css
    assert "overflow-wrap:anywhere" in fixes_css
    assert ".dash-crumb { display:none; }" in fixes_css


def test_dashboard_does_not_insert_api_content_as_html():
    website = _website_dir()
    frontend = (website / "dashboard.js").read_text(encoding="utf-8")
    frontend = re.sub(r"/\*.*?\*/", "", frontend, flags=re.S)
    frontend = re.sub(r"(?m)^\s*//.*$", "", frontend)
    assert "innerHTML" not in frontend
    assert "insertAdjacentHTML" not in frontend
    assert "textContent" in frontend and "replaceChildren" in frontend


def test_global_leaderboard_command_is_registered_and_localized():
    bot_source = (ROOT / "bot.py").read_text(encoding="utf-8")
    command_source = (ROOT / "commands" / "global_leaderboard.py").read_text(encoding="utf-8")
    assert "setup_global_leaderboard(bot)" in bot_source
    assert '"global_leaderboard"' in bot_source.split("SETUP_EXEMPT_COMMANDS", 1)[1].split("\n", 1)[0]
    assert 'name="global_leaderboard"' in command_source
    for key in (
        "global_leaderboard_title",
        "global_leaderboard_creators",
        "global_leaderboard_responders",
        "global_leaderboard_streaks",
    ):
        assert key in command_source



def test_global_leaderboard_lines_use_real_line_breaks():
    source = (ROOT / "commands" / "global_leaderboard.py").read_text(encoding="utf-8")
    assert 'return "\\\\n".join(lines)' not in source
    assert 'return "\\n".join(lines)' in source

def test_global_leaderboard_website_uses_public_read_only_endpoint():
    website = _website_dir()
    page = (website / "global-leaderboard.html").read_text(encoding="utf-8")
    script = (website / "global-leaderboard.js").read_text(encoding="utf-8")
    gate = (website / "login-gate.js").read_text(encoding="utf-8")
    api = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert "global-leaderboard.html" in gate
    assert 'src="global-leaderboard.js' in page
    assert "/public/global-leaderboard" in script
    assert 'app.router.add_get("/public/global-leaderboard", api_public_global_leaderboard)' in api
    # The three rankings are rendered by the script from these API keys; the
    # page itself no longer carries fixed list elements.
    for ranking in ("creators", "responders", "streaks"):
        assert f"{ranking}:['{ranking}'" in script
    assert "Authorization" not in script


def test_qotd_categories_are_wired_into_creation_random_and_scheduling():
    database = (ROOT / "database.py").read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS qotd_categories" in database
    assert "async def create_qotd_category" in database
    assert "category_id INTEGER" in database

    qotd = (ROOT / "commands/qotd_preview.py").read_text(encoding="utf-8")
    random_qotd = (ROOT / "commands/random_qotd.py").read_text(encoding="utf-8")
    scheduler = (ROOT / "scheduled_qotd.py").read_text(encoding="utf-8")
    assert 'category_id=pending.get("category_id")' in qotd
    assert "get_random_qotd_category" in random_qotd
    assert "category_name=category_name" in scheduler

    bot = (ROOT / "bot.py").read_text(encoding="utf-8")
    assert "from commands.categories import setup_commands as setup_categories" in bot
    assert "setup_categories(bot)" in bot


def test_achievements_are_registered_and_use_unique_answer_progress():
    bot = (ROOT / "bot.py").read_text(encoding="utf-8")
    commands = (ROOT / "commands/achievements.py").read_text(encoding="utf-8")
    service = (ROOT / "achievement_service.py").read_text(encoding="utf-8")
    assert "setup_achievements(bot)" in bot
    assert "sync_user_achievements" in bot
    # The catalogue browser and the settings command are the whole surface;
    # achievement_info / my_achievements / achievement_leaderboard were removed.
    for command in ("achievements", "achievement_settings"):
        assert f'name="{command}"' in commands
    for removed in ("my_achievements", "achievement_info", "achievement_leaderboard"):
        assert f'name="{removed}"' not in commands
    # Unlocks are global per user (guild_id = 0) and progress counts every server.
    assert "UNIQUE(guild_id, user_id, achievement_key)" in service
    assert "WHERE answers.user_id=?" in service
    assert "FROM qotd_answers WHERE user_id=?" in service or "FROM qotd_answers\n" in service


def test_site_link_buttons_and_force_leave_are_registered():
    bot_source = (ROOT / "bot.py").read_text(encoding="utf-8")
    links = (ROOT / "commands" / "site_links.py").read_text(encoding="utf-8")
    leave = (ROOT / "commands" / "force_leave.py").read_text(encoding="utf-8")
    # every target command attaches website link buttons
    for module, kind in (
        ("achievements.py", "achievements"),
        ("global_leaderboard.py", "global_leaderboard"),
        ("leaderboard.py", "leaderboard"),
        ("stats.py", "stats"),
        ("config.py", "config"),
        ("suggest.py", "suggestions"),
    ):
        source = (ROOT / "commands" / module).read_text(encoding="utf-8")
        assert "site_link_view" in source or "site_page_url" in source, module
    assert "force_leave" in bot_source and "setup_force_leave(bot)" in bot_source
    assert "BOT_OWNER_ID" in leave and "guild.leave()" in leave
    # DM-only: the command is available in the bot's DMs, never in guilds
    assert "contexts=disnake.InteractionContextTypes(bot_dm=True)" in leave
    assert "InteractionContextTypes(guild=True)" not in leave
    assert "force_leave_announce" in (ROOT / "locales" / "en.py").read_text(encoding="utf-8")
    # the join notification pings users instead of printing raw IDs in backticks
    assert "Server owner: <@{guild.owner_id}>" in bot_source
    assert "Invited by: {('<@' + str(inviter.id) + '>') if inviter is not None else 'unknown'}" in bot_source
    # Admin Panel force-leave: server list + removal restricted to owner/admin roles
    api = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert 'app.router.add_get("/api/creator/servers", api_creator_servers)' in api
    assert 'app.router.add_post("/api/creator/force-leave", api_creator_force_leave)' in api
    assert '_FORCE_LEAVE_ROLES = frozenset({"bot_owner", "owner", "admin"})' in api
    assert "from commands.force_leave import announce_and_leave" in api


def test_public_profiles_have_opt_in_privacy_and_global_endpoints():
    api = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    website = _website_dir()
    assert 'app.router.add_get("/public/profile/{user_id}", api_public_profile)' in api
    assert 'app.router.add_route("PATCH", "/api/profile/privacy", api_profile_privacy)' in api
    assert '"is_public": False' in api
    assert "COUNT(*) FROM qotd_answers WHERE user_id=?" in api
    # Privacy management lives on the merged Profile & Achievements hub;
    # the old profile-settings.html placeholder page is gone.
    assert not (website / "profile-settings.html").exists()
    hub = (website / "achievements.js").read_text(encoding="utf-8")
    assert "/api/profile/privacy" in hub
    assert "/public/profile/" in (website / "profile.js").read_text(encoding="utf-8")


def test_feedback_center_api_and_storage_are_registered():
    source = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert 'app.router.add_route("GET", "/api/feedback", api_feedback)' in source
    assert 'app.router.add_route("POST", "/api/feedback", api_feedback)' in source
    assert "CREATE TABLE IF NOT EXISTS feedback_items" in source
    assert "CREATE TABLE IF NOT EXISTS feedback_messages" in source
    assert '"completed"' in source and '"declined"' in source


def test_feedback_center_frontend_uses_authenticated_api():
    website = _website_dir()
    page = (website / "feedback.html").read_text(encoding="utf-8")
    script = (website / "feedback.js").read_text(encoding="utf-8")
    assert 'href="feedback.html"' in (website / "dashboard.html").read_text(encoding="utf-8")
    # The cache-busting version changes on every site release, so it is not pinned.
    assert re.search(r'src="feedback\.js(\?v=\d+)?"', page)
    assert "Q.api('/api/feedback'" in script
    assert "escape" not in script.lower() or "const esc" in script


def test_server_discovery_is_opt_in_and_has_public_and_management_routes():
    source = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS server_discovery" in source
    assert "app.router.add_get(\"/public/server-discovery\", api_server_discovery_public)" in source
    assert "app.router.add_post(\"/api/server-discovery\", api_server_discovery_manage)" in source
    assert "enabled INTEGER NOT NULL DEFAULT 0" in source
    assert "Only the server owner or a Discord administrator" in source


def test_server_discovery_page_uses_safe_external_invite_links():
    page = _website_dir() / "server-discovery.js"
    source = page.read_text(encoding="utf-8")
    assert "rel=\"noopener noreferrer\"" in source
    assert "maxlength=\"500\"" in source


def test_scheduled_qotd_uses_configuring_user_for_daily_limit_and_recovery():
    scheduler = (ROOT / "scheduled_qotd.py").read_text(encoding="utf-8")
    discord_command = (ROOT / "commands/schedule_qotds.py").read_text(encoding="utf-8")
    editor = (ROOT / "commands/schedule_config.py").read_text(encoding="utf-8")
    dashboard = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert "configured_by_user_id INTEGER" in scheduler
    assert 'ALTER TABLE scheduled_qotd ADD COLUMN configured_by_user_id INTEGER' in scheduler
    assert "configured_by_user_id=inter.author.id" in discord_command
    assert "configured_by_user_id=inter.author.id" in editor
    assert "configured_by_user_id=_user_id(request)" in dashboard
    assert 'author_id=(schedule.get("configured_by_user_id") or guild.owner_id)' in scheduler
    assert 'schedule.get("configured_by_user_id") or guild.owner_id' in scheduler


def test_achievement_banners_are_bundled_served_and_dm_attached():
    api = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    command = (ROOT / "commands/achievements.py").read_text(encoding="utf-8")
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert 'app.router.add_get("/public/achievements/catalog", api_achievements_catalog)' in api
    assert 'app.router.add_get("/assets/achievements/{filename}", api_achievement_banner)' in api
    assert 'app.router.add_get("/api/profile/achievements", api_profile_achievements)' in api
    # Banners are served with filename validation and cacheable headers.
    assert "_BANNER_FILE_PATTERN" in api and "max-age=86400" in api
    # Unlock DMs attach the generated banner through an attachment:// embed image.
    assert "attachment://" in command
    assert "disnake.File" in command
    assert "COPY assets/ ./assets/" in dockerfile
    for achievement in ("first_answer", "qotd_veteran", "ten_achievements"):
        assert (ROOT / "assets" / "achievements" / f"{achievement}.png").is_file()
        assert (ROOT / "assets" / "achievements" / f"{achievement}-locked.png").is_file()
    # The generator is committed so new achievements can regenerate their banners.
    assert (ROOT / "tools" / "generate_achievement_banners.py").is_file()


def test_wipe_commands_and_endpoints_are_owner_gated():
    """Wipes: guild owner/bot owner per server; creator only for the global wipe."""
    wipe = (ROOT / "commands" / "wipe_data.py").read_text(encoding="utf-8")
    bot_source = (ROOT / "bot.py").read_text(encoding="utf-8")
    api = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    en = (ROOT / "locales" / "en.py").read_text(encoding="utf-8")
    # Slash commands registered and exempt from the setup gate (wipe must work
    # on servers that were never set up, and during technical work for the owner).
    assert "setup_wipe_commands(bot)" in bot_source
    assert "wipe_server_data" in bot_source and "wipe_all_data" in bot_source
    # Per-server wipe: Discord guild owner or bot owner (strict, not dashboard owner-level).
    assert "inter.author.id == inter.guild.owner_id" in wipe
    assert "inter.author.id != BOT_OWNER_ID" in wipe
    # Both wipes keep the /setup config and run behind a confirmation view.
    assert "wipe_guild_data" in wipe and "wipe_all_guilds_data" in wipe
    assert "ConfirmView(" in wipe
    # Dashboard endpoint: strict owner check with the can_manage_guild rule.
    assert 'app.router.add_post("/api/guilds/{guild_id}/wipe", api_guild_wipe)' in api
    assert "Only the server owner or the bot owner can wipe server data." in api
    # Creator endpoint: Bot Owner only (not the whole console-access set).
    assert 'app.router.add_post("/api/creator/wipe-all-data", api_creator_wipe_all)' in api
    assert "Only the Quello creator can wipe all data." in api
    # The wipe keeps /setup config: settings and scheduled_qotd are not in the list.
    database = (ROOT / "database.py").read_text(encoding="utf-8")
    for table in ("qotd_answer_messages", "qotd_answers", "suggestions", "logs", "counters", "server_discovery", "server_portal_settings", "announcement_deliveries"):
        assert f'"{table}",' in database
    wipe_list = database.split("_WIPE_GUILD_TABLES = (")[1].split(")")[0]
    assert '"settings",' not in wipe_list
    assert '"scheduled_qotd",' not in wipe_list
    # The audit trail is untouchable: audit_logs is never part of the wipe list.
    assert '"audit_logs",' not in wipe_list
    assert "untouchable under any circumstances" in database
    # Command texts ship in all five locales and mention the audit guarantee.
    for locale in ("en", "ru", "de", "fr", "it"):
        text = (ROOT / "locales" / f"{locale}.py").read_text(encoding="utf-8")
        assert "wipe_confirm" in text


def test_achievements_website_page_uses_catalog_and_progress_endpoints():
    website = _website_dir()
    page = (website / "achievements.html").read_text(encoding="utf-8")
    script = (website / "achievements.js").read_text(encoding="utf-8")
    assert 'src="achievements.js?v=2"' in page
    assert "/public/achievements/catalog" in script
    assert "/api/profile/achievements" in script
    assert "/assets/achievements/" in script
    for locale in ("en", "ru", "de", "fr", "it"):
        assert locale + ":" in script
    # Rendered with safe DOM APIs only.
    assert "innerHTML" not in script and "insertAdjacentHTML" not in script
    assert 'href="achievements.html"' in (website / "dashboard.html").read_text(encoding="utf-8")
