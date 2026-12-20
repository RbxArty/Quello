# Copyright (c) 2026 Quello. All rights reserved.
"""Small HTTP API that lets the website edit a server's QOTD configuration.

It runs inside the bot process (aiohttp is already installed as a dependency of
disnake), so it reads roles and channels straight from the bot's cache and
writes through the same database functions as the /config command.

Authorization mirrors the Discord commands:
  * owner      - the server owner or the bot owner: everything, including
                 changing settings and the Maintenance / Lock switches and
                 reading the logs and the audit log (like /config and /logs);
  * moderator  - members with the server's allowed role: can view the settings
                 but not change them, and can publish and edit QOTDs and review
                 suggestions (like /qotd, /edit and /suggestions).

Flow:
  site -> GET  /auth/login      -> Discord OAuth2 (scope: identify)
  Discord -> GET /auth/callback -> signed session token
  API -> redirect to <site>/dashboard.html#token=...
  site -> /api/* with "Authorization: Bearer <token>"

The token is stateless (HMAC-signed), so restarting the bot does not log
everyone out. Cross-site cookies are not used, because the site and the API
are on different domains.
"""
import base64
import hashlib
import hmac
import json
import logging
import math
import os
import re
import secrets
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit

import aiohttp
import aiosqlite
import disnake
from aiohttp import web
from core.developer_authorization import (
    build_developer_team_role_map,
    build_developer_team_roster,
    has_console_access,
)

from achievement_catalog import ACHIEVEMENTS, BY_KEY as _ACH_BY_KEY, CATEGORY_NAMES, RARITY_NAMES
from audit import flush_audit_queue, get_audit_worker_status_async, record_event
from commands.config import (
    CHANNEL_SETTINGS,
    CLEARABLE_SETTINGS,
    ROLE_SETTINGS,
    SETTING_FIELDS,
    TOGGLE_SETTINGS,
)
from config import (
    APP_VERSION,
    BOT_OWNER_ID,
    DASHBOARD_ENABLED,
    DASHBOARD_HOST,
    DASHBOARD_PORT,
    DASHBOARD_PUBLIC_URL,
    DASHBOARD_SESSION_DAYS,
    DASHBOARD_SESSION_SECRET,
    DATABASE,
    DASHBOARD_SITE_URL,
    DISCORD_CLIENT_ID,
    DISCORD_CLIENT_SECRET,
)
from database import (
    add_log,
    delete_logs,
    database_health_check,
    get_database_backup_status,
    count_pending_suggestions,
    get_audit_logs,
    get_audit_logs_count,
    get_logs,
    get_logs_count,
    get_global_logs,
    get_global_logs_count,
    get_global_audit_logs,
    get_global_audit_logs_count,
    get_qotd_by_id,
    reset_qotd_counter,
    get_settings,
    get_qotd_stats_for_language,
    get_qotd_leaderboard,
    get_qotd_responder_leaderboard,
    get_global_qotd_creator_leaderboard,
    get_global_qotd_responder_leaderboard,
    get_global_qotd_streak_leaderboard,
    save_settings,
    get_suggestion,
    list_pending_suggestions,
    list_recent_qotds,
    set_server_qotd_state,
    update_settings_fields,
    create_announcement,
    update_announcement,
    get_announcement,
    list_announcements,
    wipe_guild_data,
    wipe_all_guilds_data,
    count_configured_guilds,
    upsert_announcement_delivery,
    delete_announcement,
    get_global_state,
    set_global_state,
    list_wipe_batches,
    undo_wipe_batch,
    upsert_dashboard_session,
    list_dashboard_sessions,
    dashboard_session_is_active,
    revoke_dashboard_session,
    revoke_dashboard_sessions_for_user,
    revoke_all_dashboard_sessions,
)
from locales import _invalidate_language_cache, get_text
from scheduled_qotd import GROQ_API_KEY, LLM_API_URL, get_schedule, save_schedule, generate_question, _recent_questions
from qotd_service import (
    REQUIRED_PERMISSIONS,
    QotdServiceError,
    approve_suggestion,
    edit_published_qotd,
    delete_published_qotd,
    missing_permissions,
    publish_qotd,
    reject_suggestion,
)

logger = logging.getLogger("qotd.dashboard")

DISCORD_API = "https://discord.com/api/v10"
DISCORD_AUTHORIZE = "https://discord.com/oauth2/authorize"
STATE_TTL = 10 * 60
OAUTH_STATE_COOKIE = "quello_oauth_state"
LANGUAGES = ("en", "ru", "de", "fr", "it")
WRITE_LIMIT = (20, 60)  # at most 20 saves per 60 seconds per user
GLOBAL_LEADERBOARD_USER_CACHE = {}
GLOBAL_LEADERBOARD_USER_CACHE_TTL = 60 * 60

SITE_ORIGIN = "{0.scheme}://{0.netloc}".format(urlsplit(DASHBOARD_SITE_URL))
DOCS_URL = f"{DASHBOARD_SITE_URL}/#home"


class ApiError(Exception):
    def __init__(self, status, code, message=None):
        super().__init__(message or code)
        self.status = status
        self.code = code
        self.message = message or code


# ---------------------------------------------------------------------------
# Signed tokens (sessions and OAuth state)
# ---------------------------------------------------------------------------

def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _signature(body: str, secret: str) -> str:
    return _b64(hmac.new(secret.encode(), body.encode("ascii"), hashlib.sha256).digest())


def sign_token(payload: dict, secret: str) -> str:
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    return f"{body}.{_signature(body, secret)}"


def verify_token(token, kind: str, secret: str, now=None):
    """Return the payload of a valid, unexpired token of the given kind, else None."""
    if not isinstance(token, str) or token.count(".") != 1:
        return None
    body, signature = token.split(".")
    if not hmac.compare_digest(signature, _signature(body, secret)):
        return None
    try:
        payload = json.loads(_unb64(body))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(payload, dict) or payload.get("t") != kind:
        return None
    expires_at = payload.get("exp")
    # Reject malformed expiry values and treat the exact expiry instant as
    # expired. This keeps session and OAuth-state validation fail-closed.
    if isinstance(expires_at, bool) or not isinstance(expires_at, (int, float)):
        return None
    current_time = time.time() if now is None else now
    if isinstance(current_time, bool) or not isinstance(current_time, (int, float)):
        return None
    if not math.isfinite(expires_at) or not math.isfinite(current_time) or expires_at <= current_time:
        return None
    return payload


def make_session(user: dict, secret: str, days: int, now=None, manageable_guilds=None) -> str:
    return sign_token(
        {
            "t": "session",
            "sid": secrets.token_urlsafe(18),
            "uid": str(user["id"]),
            "name": user.get("global_name") or user.get("username") or "User",
            "avatar": user.get("avatar"),
            "banner": user.get("banner"),
            "manageable_guilds": [str(x) for x in (manageable_guilds or [])],
            "exp": int((time.time() if now is None else now) + days * 86400),
        },
        secret,
    )


def make_state(secret: str, now=None) -> str:
    return sign_token(
        {
            "t": "state",
            "n": secrets.token_urlsafe(12),
            "exp": int((time.time() if now is None else now) + STATE_TTL),
        },
        secret,
    )


def avatar_url(user_id: int, avatar_hash) -> str:
    if avatar_hash:
        extension = "gif" if str(avatar_hash).startswith("a_") else "png"
        return f"https://cdn.discordapp.com/avatars/{user_id}/{avatar_hash}.{extension}?size=128"
    return f"https://cdn.discordapp.com/embed/avatars/{(int(user_id) >> 22) % 6}.png"


def discord_banner_url(user_id: int, banner_hash) -> str | None:
    """Build a CDN URL for a Discord profile banner when Discord exposes one."""
    if not banner_hash:
        return None
    extension = "gif" if str(banner_hash).startswith("a_") else "png"
    return f"https://cdn.discordapp.com/banners/{int(user_id)}/{banner_hash}.{extension}?size=1024"


def user_banner_url(user) -> str | None:
    """Return a fetched Discord user's banner URL without assuming one exists."""
    banner = getattr(user, "banner", None)
    if banner is None:
        return None
    try:
        return str(banner.url)
    except (AttributeError, TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Permissions and serialisation
# ---------------------------------------------------------------------------

def can_manage_guild(user_id: int, guild) -> bool:
    """Same rule as /config: bot owner or the server owner."""
    return user_id == BOT_OWNER_ID or user_id == guild.owner_id


MEMBER_CACHE_TTL = 300  # Discord member-role checks hit the API on cache miss; 5 min keeps repeat visits fast
_member_roles = {}  # (guild_id, user_id) -> (checked_at, {role ids})

# Read-through cache for heavy dashboard GETs. Statistics, the server
# leaderboard and the recent-QOTD list are re-rendered on every tab click
# but their underlying data changes rarely; a short TTL removes the
# repeated GROUP BY scans while keeping staleness imperceptible.
_READ_CACHE = {}
_READ_CACHE_TTL = 20.0  # seconds


def _read_cache_get(key):
    hit = _READ_CACHE.get(key)
    if hit and time.monotonic() - hit[0] < _READ_CACHE_TTL:
        return hit[1]
    return None


def _read_cache_put(key, payload):
    _READ_CACHE[key] = (time.monotonic(), payload)
    return payload


def _invalidate_guild_cache(guild_id):
    """Drop cached reads for one guild; called from every mutating handler."""
    prefix = "g{}:".format(int(guild_id))
    for key in [k for k in _READ_CACHE if k.startswith(prefix)]:
        _READ_CACHE.pop(key, None)


async def _member_role_ids(guild, user_id: int):
    """Role ids of a member; cached briefly because it can cost a Discord request."""
    key = (guild.id, user_id)
    cached = _member_roles.get(key)
    now = time.monotonic()
    if cached is not None and now - cached[0] < MEMBER_CACHE_TTL:
        return cached[1]
    member = guild.get_member(user_id)
    if member is None:
        try:
            member = await guild.fetch_member(user_id)
        except (disnake.NotFound, disnake.HTTPException):
            member = None
    role_ids = {int(role.id) for role in member.roles} if member is not None else set()
    _member_roles[key] = (now, role_ids)
    return role_ids


async def get_access(user_id: int, guild, settings=None, manageable_guilds=None):
    """"owner", "moderator" (holds the allowed role) or None."""
    if can_manage_guild(user_id, guild) or str(guild.id) in {str(x) for x in (manageable_guilds or [])}:
        return "owner"
    if settings is None:
        settings = await get_settings(guild.id)
    if settings is None or settings["allowed_role_id"] is None:
        return None
    if int(settings["allowed_role_id"]) in await _member_role_ids(guild, user_id):
        return "moderator"
    return None


def _sid(value):
    return None if value is None else str(value)


def _inactivity_months(row):
    """The configured inactivity period; defaults to 3 months."""
    try:
        value = row["inactivity_leave_months"]
    except (KeyError, IndexError):
        return 3
    try:
        months = int(value)
    except (TypeError, ValueError):
        return 3
    return months if months in (0, 1, 3, 6, 12) else 3


def serialize_config(row) -> dict:
    return {
        "mention_role": _sid(row["role_id"]),
        "allowed_role": _sid(row["allowed_role_id"]),
        "qotd_channel": _sid(row["qotd_channel_id"]),
        "announcement_channel": _sid(row["announcement_channel_id"]),
        "weekly_summary_channel": _sid(row["weekly_summary_channel_id"]),
        "bot_language": row["bot_language"],
        "mention_everyone": bool(row["mention_everyone"]),
        "mention_here": bool(row["mention_here"]),
        "inactivity_leave": str(_inactivity_months(row)),
        "weekly_summary": bool(row["weekly_summary"]),
        "maintenance": bool(row["maintenance_enabled"]),
        "lock": bool(row["lock_enabled"]),
    }


def _icon_url(guild):
    icon = getattr(guild, "icon", None)
    if not icon:
        return None
    try:
        return str(icon.with_size(128).url)
    except Exception:
        return str(icon.url)


def serialize_guild(guild) -> dict:
    return {
        "id": str(guild.id),
        "name": guild.name,
        "icon": _icon_url(guild),
        "member_count": getattr(guild, "member_count", None),
    }


def serialize_roles(guild) -> list:
    roles = [r for r in guild.roles if r.id != guild.id and not r.managed]
    roles.sort(key=lambda r: r.position, reverse=True)
    return [{"id": str(r.id), "name": r.name, "color": f"#{r.color.value:06x}" if r.color.value else None} for r in roles]


def serialize_channels(guild) -> list:
    channels = sorted(guild.text_channels, key=lambda c: (c.category.position if c.category else -1, c.position))
    return [
        {
            "id": str(c.id),
            "name": c.name,
            "category": c.category.name if c.category else None,
            # Permissions the bot lacks here; the site warns before saving or posting.
            "missing": missing_permissions(guild, c),
        }
        for c in channels
    ]


def parse_id(value):
    """Accept a snowflake as a digit string (or int); anything else is invalid."""
    if isinstance(value, bool):
        raise ValueError("not an id")
    if isinstance(value, int) and value > 0:
        return value
    if isinstance(value, str) and value.isdigit() and 0 < len(value) <= 20:
        return int(value)
    raise ValueError("not an id")


def validate_changes(guild, body, current) -> dict:
    """Turn a request body into {database column: value}, changed fields only."""
    if not isinstance(body, dict) or not body:
        raise ApiError(400, "empty_body", "Send a JSON object with the settings to change.")
    unknown = set(body) - set(SETTING_FIELDS)
    if unknown:
        raise ApiError(400, "unknown_field", f"Unknown settings: {', '.join(sorted(unknown))}")

    fields = {}
    for setting, value in body.items():
        column = SETTING_FIELDS[setting]
        if setting in ROLE_SETTINGS:
            if value is None:
                if setting not in CLEARABLE_SETTINGS:
                    raise ApiError(400, "not_clearable", f"{setting} cannot be cleared.")
                new = None
            else:
                try:
                    role_id = parse_id(value)
                except ValueError:
                    raise ApiError(400, "invalid_id", f"{setting} must be a role ID.") from None
                role = guild.get_role(role_id)
                if role is None or role.id == guild.id:
                    raise ApiError(400, "invalid_role", f"{setting}: role not found in this server.")
                new = role.id
        elif setting in CHANNEL_SETTINGS:
            if value is None:
                new = None
            else:
                try:
                    channel_id = parse_id(value)
                except ValueError:
                    raise ApiError(400, "invalid_id", f"{setting} must be a channel ID.") from None
                channel = guild.get_channel(channel_id)
                if not isinstance(channel, disnake.TextChannel):
                    raise ApiError(400, "invalid_channel", f"{setting}: text channel not found in this server.")
                required = REQUIRED_PERMISSIONS + (("embed_links",) if setting == "announcement_channel" else ())
                permissions = channel.permissions_for(guild.me)
                blocked = [name for name in required if not getattr(permissions, name, False)]
                if blocked:
                    raise ApiError(
                        400, "channel_no_access",
                        f"Quello cannot post in #{channel.name}: missing {', '.join(blocked)}. "
                        "Give the bot those permissions in Discord first.",
                    )
                new = channel.id
        elif setting == "bot_language":
            if value not in LANGUAGES:
                raise ApiError(400, "invalid_language", "bot_language must be one of: en, ru, de, fr, it.")
            new = value
        elif setting == "inactivity_leave":
            try:
                months = int(value)
            except (TypeError, ValueError):
                raise ApiError(400, "invalid_inactivity", "inactivity_leave must be one of: 0, 1, 3, 6, 12.") from None
            if months not in (0, 1, 3, 6, 12):
                raise ApiError(400, "invalid_inactivity", "inactivity_leave must be one of: 0, 1, 3, 6, 12.")
            new = months
        else:  # TOGGLE_SETTINGS
            if not isinstance(value, bool):
                raise ApiError(400, "invalid_toggle", f"{setting} must be true or false.")
            new = int(value)
        if new != current[column]:
            fields[column] = new
    return fields


# ---------------------------------------------------------------------------
# Small in-memory rate limiter for saves
# ---------------------------------------------------------------------------
_writes = {}


def rate_limited(user_id: str, now=None) -> bool:
    limit, window = WRITE_LIMIT
    now = time.monotonic() if now is None else now
    recent = [t for t in _writes.get(user_id, []) if now - t < window]
    if len(recent) >= limit:
        _writes[user_id] = recent
        return True
    recent.append(now)
    _writes[user_id] = recent
    return False


# ---------------------------------------------------------------------------
# HTTP layer
# ---------------------------------------------------------------------------

def _json(data, status=200):
    return web.json_response(data, status=status, headers={"Cache-Control": "no-store"})


@web.middleware
async def middleware(request, handler):
    origin = request.headers.get("Origin")
    cors = {}
    if origin == SITE_ORIGIN:
        cors = {
            "Access-Control-Allow-Origin": SITE_ORIGIN,
            "Access-Control-Allow-Headers": "Authorization, Content-Type",
            "Access-Control-Allow-Methods": "GET, POST, PATCH, DELETE, OPTIONS",
            "Access-Control-Max-Age": "600",
            "Vary": "Origin",
        }
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=cors)
    try:
        await refresh_technical_work_state()
        if request.path.startswith("/api/"):
            payload = verify_token(
                request.headers.get("Authorization", "").removeprefix("Bearer ").strip(),
                "session",
                DASHBOARD_SESSION_SECRET,
            )
            if payload is None:
                raise ApiError(401, "unauthorized", "Sign in again.")
            request["user"] = payload
            request["developer_team_role"] = await get_developer_team_role(
                request.app["bot"], int(payload.get("uid", 0))
            )
            sid = payload.get("sid")
            if sid and not await dashboard_session_is_active(sid):
                raise ApiError(401, "session_revoked", "This Dashboard session has ended. Sign in again.")
            # Technical Work Mode pauses Dashboard ACTIONS for everyone except the
            # Admin Panel roles. Reads (GET/HEAD) stay available so the dashboard
            # can render its "technical work in progress" banner; only mutating
            # requests are refused.
            is_bot_owner = str(payload.get("uid", "")) == str(BOT_OWNER_ID)
            is_admin_panel_user = is_bot_owner or has_console_access(request.get("developer_team_role"))
            if TECHNICAL_WORK.get("enabled") and not is_admin_panel_user:
                if request.method not in ("GET", "HEAD") and request.path != "/api/me":
                    raise ApiError(503, "technical_work", TECHNICAL_WORK.get("reason") or "Quello is temporarily unavailable for technical work.")
        response = await handler(request)
    except (ApiError, QotdServiceError) as error:
        response = _json({"error": error.code, "message": error.message}, error.status)
    except web.HTTPException as http_error:
        # Router 404/405 etc. must still carry CORS headers, otherwise the browser
        # hides the real status and reports a bare "Failed to fetch".
        http_error.headers.update(cors)
        raise
    except Exception:
        logger.exception("Dashboard request failed: %s %s", request.method, request.path)
        response = _json({"error": "server_error", "message": "Something went wrong."}, 500)
    response.headers.update(cors)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


async def health(request):
    return _json({"ok": True})


def _oauth_state_is_valid(query_state, cookie_state) -> bool:
    """Require the signed OAuth state to match the browser that started login."""
    if not isinstance(query_state, str) or not isinstance(cookie_state, str):
        return False
    if not hmac.compare_digest(query_state, cookie_state):
        return False
    return verify_token(query_state, "state", DASHBOARD_SESSION_SECRET) is not None


def _auth_redirect(location, *, clear_state=False):
    response = web.HTTPFound(location)
    if clear_state:
        response.set_cookie(
            OAUTH_STATE_COOKIE,
            "",
            max_age=0,
            path="/auth/callback",
            secure=urlsplit(DASHBOARD_PUBLIC_URL).scheme == "https",
            httponly=True,
            samesite="Lax",
        )
    return response


async def auth_login(request):
    state = make_state(DASHBOARD_SESSION_SECRET)
    query = urlencode({
        "client_id": DISCORD_CLIENT_ID,
        "response_type": "code",
        "scope": "identify guilds",
        "redirect_uri": f"{DASHBOARD_PUBLIC_URL}/auth/callback",
        "state": state,
        "prompt": "none",
    })
    response = web.HTTPFound(f"{DISCORD_AUTHORIZE}?{query}")
    response.set_cookie(
        OAUTH_STATE_COOKIE,
        state,
        max_age=STATE_TTL,
        path="/auth/callback",
        secure=urlsplit(DASHBOARD_PUBLIC_URL).scheme == "https",
        httponly=True,
        samesite="Lax",
    )
    raise response


async def _exchange_code(code):
    timeout = aiohttp.ClientTimeout(total=10)
    async with aiohttp.ClientSession(timeout=timeout) as http:
        async with http.post(
            f"{DISCORD_API}/oauth2/token",
            data={
                "client_id": DISCORD_CLIENT_ID,
                "client_secret": DISCORD_CLIENT_SECRET,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": f"{DASHBOARD_PUBLIC_URL}/auth/callback",
            },
        ) as response:
            if response.status != 200:
                raise ApiError(502, "oauth_failed", "Discord rejected the sign-in.")
            access_token = (await response.json())["access_token"]
        async with http.get(
            f"{DISCORD_API}/users/@me",
            headers={"Authorization": f"Bearer {access_token}"},
        ) as response:
            if response.status != 200:
                raise ApiError(502, "oauth_failed", "Could not read the Discord profile.")
            user = await response.json()
        async with http.get(
            f"{DISCORD_API}/users/@me/guilds",
            headers={"Authorization": f"Bearer {access_token}"},
        ) as response:
            if response.status != 200:
                raise ApiError(502, "oauth_failed", "Could not read your Discord server permissions.")
            user_guilds = await response.json()
        # Keep only guilds where the user is owner or has Administrator (0x8).
        manageable_guilds = [
            str(item["id"]) for item in user_guilds
            if item.get("owner") or (int(item.get("permissions", "0")) & 0x8) == 0x8
        ]
        # The Discord token is not needed after this; revoke it (best effort).
        try:
            await http.post(
                f"{DISCORD_API}/oauth2/token/revoke",
                data={
                    "client_id": DISCORD_CLIENT_ID,
                    "client_secret": DISCORD_CLIENT_SECRET,
                    "token": access_token,
                    "token_type_hint": "access_token",
                },
            )
        except Exception:
            logger.info("Could not revoke the Discord OAuth token.")
    return user, manageable_guilds


async def auth_callback(request):
    # The person pressed "Cancel" on the Discord screen -> documentation.
    if request.query.get("error"):
        raise _auth_redirect(DOCS_URL, clear_state=True)
    if not _oauth_state_is_valid(
        request.query.get("state"), request.cookies.get(OAUTH_STATE_COOKIE)
    ):
        raise _auth_redirect(f"{DASHBOARD_SITE_URL}/login.html?error=state", clear_state=True)
    code = request.query.get("code")
    if not code:
        raise _auth_redirect(f"{DASHBOARD_SITE_URL}/login.html?error=auth", clear_state=True)
    try:
        user, manageable_guilds = await _exchange_code(code)
    except ApiError:
        raise _auth_redirect(f"{DASHBOARD_SITE_URL}/login.html?error=auth", clear_state=True) from None
    token = make_session(user, DASHBOARD_SESSION_SECRET, DASHBOARD_SESSION_DAYS, manageable_guilds=manageable_guilds)
    payload = verify_token(token, "session", DASHBOARD_SESSION_SECRET)
    session = {
        "sid": payload["sid"], "uid": str(user["id"]),
        "name": user.get("global_name") or user.get("username") or "User",
        "avatar": user.get("avatar"), "banner": user.get("banner"), "created_at": int(time.time()),
        "expires_at": payload["exp"], "revoked": False,
    }
    await upsert_dashboard_session(session)
    ACTIVE_DASHBOARD_SESSIONS[payload["sid"]] = session
    raise _auth_redirect(f"{DASHBOARD_SITE_URL}/dashboard.html#token={token}", clear_state=True)


def _user_id(request) -> int:
    return int(request["user"]["uid"])


async def api_me(request):
    user = request["user"]
    uid = int(user["uid"])
    # The signed OAuth session contains the avatar seen at login. Refresh it from
    # Discord through the bot client so profile-picture changes propagate site-wide.
    current_avatar = user.get("avatar")
    current_banner = user.get("banner")
    current_name = user.get("name")
    try:
        discord_user = await request.app["bot"].fetch_user(uid)
        current_avatar = getattr(discord_user, "avatar", None)
        current_avatar = getattr(current_avatar, "key", None) if current_avatar else None
        current_banner = getattr(discord_user, "banner", None)
        current_banner = getattr(current_banner, "key", None) if current_banner else None
        current_name = getattr(discord_user, "global_name", None) or getattr(discord_user, "name", None) or current_name
        # Update the active session cache so later requests and public profile
        # components don't keep using the stale OAuth snapshot.
        sid = user.get("sid")
        session = ACTIVE_DASHBOARD_SESSIONS.get(sid) if sid else None
        if session is not None:
            session.update(name=current_name, avatar=current_avatar, banner=current_banner)
    except Exception:
        logger.debug("Could not refresh Discord profile for user %s; using session snapshot", uid, exc_info=True)
    team_role = request.get("developer_team_role") or await get_developer_team_role(request.app["bot"], uid)
    return _json({
        "id": user["uid"],
        "name": current_name,
        "avatar": avatar_url(uid, current_avatar),
        "banner": discord_banner_url(uid, current_banner),
        "is_bot_owner": uid == BOT_OWNER_ID,
        "access_role": "bot_owner" if uid == BOT_OWNER_ID else team_role,
        "console_access": uid == BOT_OWNER_ID or has_console_access(team_role),
        "technical_work": _public_technical_work(),
    })


async def get_developer_team_role(bot, user_id):
    """Return an accepted Discord Developer Team role; fail closed on errors.

    The team must identify BOT_OWNER_ID as its owner. This prevents an
    unrelated application's team metadata from granting Quello privileges.
    Results are cached briefly to avoid repeatedly querying application info.
    """
    if int(user_id) == BOT_OWNER_ID:
        return "bot_owner"
    now = time.monotonic()
    cached = getattr(bot, "_quello_team_role_cache", None)
    if cached and cached["expires"] > now:
        return cached["roles"].get(str(user_id))
    try:
        app_info = await bot.application_info()
        team = getattr(app_info, "team", None)
        roles = build_developer_team_role_map(team, BOT_OWNER_ID)
        bot._quello_team_role_cache = {"expires": now + 15, "roles": roles}
        return roles.get(str(user_id))
    except Exception:
        logger.exception("Developer Team authorization lookup failed; denying team privileges.")
        bot._quello_team_role_cache = {"expires": now + 10, "roles": {}}
        return None


async def _discord_user_card_data(bot, user_id: int, guild=None) -> dict:
    """Resolve public Discord identity data for a user card, including their profile banner."""
    user = bot.get_user(int(user_id))
    if user is None and guild is not None:
        user = guild.get_member(int(user_id))
    if user is None:
        try:
            user = await bot.fetch_user(int(user_id))
        except (disnake.NotFound, disnake.Forbidden, disnake.HTTPException):
            user = None
    if user is None:
        return {"name": f"User {user_id}", "avatar": None, "banner": None}
    return {
        "name": getattr(user, "global_name", None) or getattr(user, "name", None) or f"User {user_id}",
        "avatar": str(user.display_avatar.url) if getattr(user, "display_avatar", None) else None,
        "banner": user_banner_url(user),
    }


async def api_creator_team(request):
    """The Developer Team from the Discord Developer Portal: name, role, status."""
    _require_console_access(request)
    bot = request.app["bot"]
    now = time.monotonic()
    cached = getattr(bot, "_quello_team_roster_cache", None)
    if cached and cached["expires"] > now:
        return _json({"members": cached["members"], "team": cached["team"]})
    try:
        app_info = await bot.application_info()
    except Exception:
        logger.exception("Developer Team roster lookup failed.")
        raise ApiError(502, "team_unavailable", "Discord could not return the Developer Team. Try again shortly.") from None
    team = getattr(app_info, "team", None)
    members = build_developer_team_roster(team)
    for member in members:
        profile = await _discord_user_card_data(bot, int(member["id"]))
        member["avatar"] = profile["avatar"]
        member["banner"] = profile["banner"]
        if profile["name"] and not member.get("name"):
            member["name"] = profile["name"]
    bot._quello_team_roster_cache = {"expires": now + 300, "members": members, "team": team is not None}
    return _json({"members": members, "team": team is not None})


async def api_creator_developer_overview(request):
    _require_console_access(request)
    role = request.get("developer_team_role") or await get_developer_team_role(request.app["bot"], _user_id(request))
    bot = request.app["bot"]
    return _json({
        "access_role": role,
        "version": APP_VERSION,
        "bot_ready": bool(bot.is_ready()),
        "guild_count": len(bot.guilds),
        "latency_ms": round(bot.latency * 1000) if bot.is_ready() and bot.latency == bot.latency and bot.latency != float("inf") else None,
        "permissions": ["view_overview", "manage_announcements", "owner_actions", "developer_actions", "view_runtime_diagnostics"],
    })


async def _guild_for(request, need="view"):
    """Find the server and the caller's access level.

    need="view"/"staff": owner/admin or moderator.  need="owner": owner/admin only.
    Unknown servers and servers the caller cannot see give the same 404.
    """
    bot = request.app["bot"]
    try:
        guild_id = parse_id(request.match_info["guild_id"])
    except ValueError:
        raise ApiError(404, "not_found", "Server not found.") from None
    guild = bot.get_guild(guild_id)
    level = await get_access(_user_id(request), guild, manageable_guilds=request["user"].get("manageable_guilds", [])) if guild is not None else None
    if level is None:
        raise ApiError(404, "not_found", "Server not found.")
    if need == "owner" and level != "owner":
        raise ApiError(403, "forbidden", "Administrator permission is required to change this setting.")
    return guild, level


async def api_guilds(request):
    bot = request.app["bot"]
    uid = _user_id(request)
    guilds = []
    for guild in sorted(bot.guilds, key=lambda g: g.name.lower()):
        settings = await get_settings(guild.id)
        level = await get_access(uid, guild, settings, request["user"].get("manageable_guilds", []))
        if level is None:
            continue
        item = serialize_guild(guild)
        item["configured"] = settings is not None
        item["access"] = level
        guilds.append(item)
    return _json({"guilds": guilds})


async def api_guild(request):
    guild, level = await _guild_for(request, "view")
    uid = _user_id(request)
    row = await get_settings(guild.id)
    return _json({
        "guild": serialize_guild(guild),
        "access": level,
        # Irreversible wipe is offered only to the exact guild owner / bot owner.
        "can_wipe": can_manage_guild(uid, guild),
        "configured": row is not None,
        "config": serialize_config(row) if row is not None else None,
        "roles": serialize_roles(guild),
        "channels": serialize_channels(guild),
    })


async def api_patch_config(request):
    guild, _level = await _guild_for(request, "owner")
    uid = _user_id(request)
    row = await get_settings(guild.id)
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None

    if row is None:
        current = {
            "role_id": None, "allowed_role_id": None, "qotd_channel_id": None,
            "announcement_channel_id": None, "weekly_summary_channel_id": None,
            "bot_language": "en", "mention_everyone": 0,
            "mention_here": 0, "inactivity_leave_months": 3,
        }
    else:
        current = row
    fields = validate_changes(guild, body, current)
    if row is None and "allowed_role_id" not in fields:
        raise ApiError(400, "allowed_role_required", "Choose an allowed manager role to finish the initial setup.")
    changed_names = []
    if fields:
        if rate_limited(str(uid)):
            raise ApiError(429, "rate_limited", "Too many saves. Try again in a minute.")
        if row is None:
            inactivity_value = fields.get("inactivity_leave_months")
            values = {
                "role_id": fields.get("role_id"),
                "allowed_role_id": fields.get("allowed_role_id"),
                "qotd_channel_id": fields.get("qotd_channel_id"),
                "announcement_channel_id": fields.get("announcement_channel_id"),
                "weekly_summary_channel_id": fields.get("weekly_summary_channel_id"),
                "bot_language": fields.get("bot_language", "en"),
                "mention_everyone": fields.get("mention_everyone", 0),
                "mention_here": fields.get("mention_here", 0),
                "inactivity_leave_months": 3 if inactivity_value is None else int(inactivity_value),
            }
            await save_settings(guild.id, **values)
        else:
            updated = await update_settings_fields(guild.id, fields)
            if not updated:
                raise ApiError(409, "not_configured", "Initial setup could not be saved.")
        _invalidate_language_cache(guild.id)
        row = await get_settings(guild.id)
        language = row["bot_language"] or "en"
        changed_names = sorted(name for name, column in SETTING_FIELDS.items() if column in fields)
        changed = ", ".join(changed_names)
        try:
            await add_log(
                guild_id=guild.id,
                action="config",
                user_id=uid,
                details=get_text(language, "log_detail_config_edit", changes=f"{changed} (web)"),
            )
        except Exception:
            logger.exception("Failed to write configuration log entry")
        await record_event(
            guild_id=guild.id,
            interaction_type="dashboard",
            name="config",
            status="success",
            user_id=uid,
            details=f"QOTD configuration edited from the website: {changed}",
        )
    return _json({"config": serialize_config(row), "changed": changed_names})



async def api_patch_state(request):
    """Update only the per-server Maintenance / Lock switches."""
    guild, _level = await _guild_for(request, "owner")
    uid = _user_id(request)
    row = await get_settings(guild.id)
    if row is None:
        raise ApiError(409, "not_configured", "Run /setup in this server first.")
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    if not isinstance(body, dict) or len(body) != 1:
        raise ApiError(400, "invalid_state", "Send exactly one state to change.")
    key, value = next(iter(body.items()))
    columns = {"maintenance": "maintenance_enabled", "lock": "lock_enabled"}
    if key not in columns or not isinstance(value, bool):
        raise ApiError(400, "invalid_state", "State must be maintenance or lock with a boolean value.")
    if rate_limited(str(uid)):
        raise ApiError(429, "rate_limited", "Too many changes. Try again in a minute.")

    column = columns[key]
    old_value = bool(row[column])
    if old_value != value:
        await set_server_qotd_state(
            guild.id,
            maintenance_enabled=value if key == "maintenance" else None,
            lock_enabled=value if key == "lock" else None,
        )
        row = await get_settings(guild.id)
        language = row["bot_language"] or "en"
        action = "maintenance" if key == "maintenance" else "lock"
        message_key = f"{key}_{'enabled' if value else 'disabled'}"
        message = get_text(language, message_key)
        try:
            await add_log(guild_id=guild.id, action=action, user_id=uid, details=f"{message} (web)")
        except Exception:
            logger.exception("Failed to write %s state log entry", key)
        await record_event(
            guild_id=guild.id, interaction_type="dashboard", name=key,
            status="success", user_id=uid,
            details=f"{key.title()} {'enabled' if value else 'disabled'} from the website",
        )
    return _json({"config": serialize_config(row), "changed": key if old_value != value else None})

# ---------------------------------------------------------------------------
# QOTDs, suggestions, logs
# ---------------------------------------------------------------------------

async def _read_json(request):
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    if not isinstance(body, dict):
        raise ApiError(400, "invalid_body", "Send a JSON object.")
    return body


def _int_query(request, name, default, low, high):
    try:
        value = int(request.query.get(name, default))
    except (TypeError, ValueError):
        return default
    return max(low, min(high, value))


def _text_query(request, name):
    value = request.query.get(name)
    return value if value and value.lower() != "all" and len(value) <= 40 else None


def _member_name(guild, user_id):
    """Display name when the member is cached; the site falls back to the id."""
    if user_id is None:
        return None
    member = guild.get_member(int(user_id))
    return member.display_name if member is not None else None


def _clip(value, limit):
    text = "" if value is None else str(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _jump_url(guild_id, channel_id, message_id):
    if not channel_id or not message_id:
        return None
    return f"https://discord.com/channels/{guild_id}/{channel_id}/{message_id}"


def serialize_qotd(guild, row) -> dict:
    return {
        "id": row["id"],
        "number": row["qotd_number"] or row["id"],
        "language": row["language"],
        "question": row["question"],
        "created_at": str(row["created_at"]),
        "author_id": _sid(row["author_id"]),
        "author_name": _member_name(guild, row["author_id"]),
        "suggested_by_id": _sid(row["suggested_by_id"]),
        "channel_id": _sid(row["channel_id"]),
        "url": _jump_url(guild.id, row["channel_id"], row["message_id"]),
        "editable": bool(row["channel_id"] and row["message_id"]),
    }


def serialize_published(result) -> dict:
    return {
        "id": result["id"],
        "number": result["number"],
        "language": result["language"],
        "channel_id": str(result["channel_id"]),
        "channel_name": result["channel_name"],
        "message_id": str(result["message_id"]),
        "thread_created": result["thread_created"],
    }


def serialize_suggestion(guild, row) -> dict:
    return {
        "id": row["id"],
        "user_id": _sid(row["user_id"]),
        "author_name": _member_name(guild, row["user_id"]),
        "question": row["question"],
        "language": row["language"] or "en",
        "created_at": str(row["created_at"]),
    }


def _write_guard(uid):
    if rate_limited(str(uid)):
        raise ApiError(429, "rate_limited", "Too many changes. Try again in a minute.")


async def _settings_or_409(guild):
    settings = await get_settings(guild.id)
    if settings is None:
        raise ApiError(409, "not_configured", "Run /setup in this server first.")
    return settings


async def api_qotds(request):
    guild, _level = await _guild_for(request, "staff")
    limit = _int_query(request, "limit", 20, 1, 50)
    offset = _int_query(request, "offset", 0, 0, 100000)
    cache_key = "g{}:qotds:{}:{}".format(guild.id, limit, offset)
    cached = _read_cache_get(cache_key)
    if cached is not None:
        return _json(cached)
    rows = await list_recent_qotds(guild.id, limit=limit, offset=offset)
    return _json(_read_cache_put(cache_key, {"qotds": [serialize_qotd(guild, row) for row in rows]}))


async def api_qotd_create(request):
    guild, _level = await _guild_for(request, "staff")
    uid = _user_id(request)
    settings = await _settings_or_409(guild)
    body = await _read_json(request)
    language = settings["bot_language"] or "en"
    if language not in LANGUAGES:
        raise ApiError(400, "invalid_language", "The configured bot language is not supported. Choose en, ru, de, fr or it in Dashboard settings.")
    channel_id = None
    if body.get("channel") not in (None, ""):
        try:
            channel_id = parse_id(body["channel"])
        except ValueError:
            raise ApiError(400, "invalid_id", "channel must be a channel ID.") from None
    _write_guard(uid)
    result = await publish_qotd(
        guild=guild, settings=settings, author_id=uid,
        question=body.get("question"), language=language, channel_id=channel_id,
    )
    _invalidate_guild_cache(guild.id)
    return _json({"qotd": serialize_published(result)}, 201)


async def api_qotd_random(request):
    """Generate and publish an AI QOTD for this server using its configured language."""
    guild, _level = await _guild_for(request, "staff")
    uid = _user_id(request)
    settings = await _settings_or_409(guild)
    if settings["maintenance_enabled"]:
        raise ApiError(409, "maintenance", "Maintenance mode is on, so QOTDs cannot be published right now.")
    if settings["lock_enabled"]:
        raise ApiError(409, "locked", "QOTD creation is locked on this server.")
    _write_guard(uid)
    language = settings["bot_language"] if settings["bot_language"] in LANGUAGES else "en"
    try:
        question = await generate_question(language, await _recent_questions(guild.id))
        result = await publish_qotd(
            guild=guild, settings=settings, author_id=uid,
            question=question, language=language,
        )
    except QotdServiceError:
        raise
    except Exception as exc:
        logger.exception("Dashboard random QOTD generation or publication failed for guild %s", guild.id)
        await record_event(
            guild_id=guild.id, interaction_type="dashboard", name="random_qotd", status="error",
            user_id=uid, details=f"AI question generation/publication failed: {type(exc).__name__}.",
        )
        raise ApiError(502, "generation_failed", "Could not generate or publish a random question. Please try again.") from None
    await record_event(
        guild_id=guild.id, interaction_type="dashboard", name="random_qotd", status="success",
        user_id=uid, channel_id=result.get("channel_id"), target_id=result.get("message_id"),
        details=f"AI-generated QOTD #{result.get('number')} published from Dashboard.",
    )
    _invalidate_guild_cache(guild.id)
    return _json({"qotd": serialize_published(result)}, 201)


async def api_qotd_edit(request):
    guild, _level = await _guild_for(request, "staff")
    uid = _user_id(request)
    try:
        qotd_id = parse_id(request.match_info["qotd_id"])
    except ValueError:
        raise ApiError(404, "not_found", "QOTD not found.") from None
    row = await get_qotd_by_id(guild.id, qotd_id)
    if row is None:
        raise ApiError(404, "not_found", "QOTD not found.")
    settings = await _settings_or_409(guild)
    body = await _read_json(request)
    _write_guard(uid)
    result = await edit_published_qotd(
        bot=request.app["bot"], guild=guild, settings=settings, qotd=row,
        new_question=body.get("question"), editor_id=uid,
    )
    _invalidate_guild_cache(guild.id)
    return _json({"qotd": result})


async def api_qotd_delete(request):
    guild, _level = await _guild_for(request, "staff")
    uid = _user_id(request)
    try:
        qotd_id = parse_id(request.match_info["qotd_id"])
    except ValueError:
        raise ApiError(404, "not_found", "QOTD not found.") from None
    row = await get_qotd_by_id(guild.id, qotd_id)
    if row is None:
        raise ApiError(404, "not_found", "QOTD not found.")
    _write_guard(uid)
    result = await delete_published_qotd(bot=request.app["bot"], guild=guild, qotd=row, deleter_id=uid)
    _invalidate_guild_cache(guild.id)
    return _json({"deleted": result})


async def api_suggestions(request):
    guild, _level = await _guild_for(request, "staff")
    rows = await list_pending_suggestions(guild.id, limit=50, offset=0)
    return _json({
        "total": await count_pending_suggestions(guild.id),
        "suggestions": [serialize_suggestion(guild, row) for row in rows],
    })


async def _pending_suggestion(request, guild):
    try:
        suggestion_id = parse_id(request.match_info["suggestion_id"])
    except ValueError:
        raise ApiError(404, "not_found", "Suggestion not found.") from None
    row = await get_suggestion(guild.id, suggestion_id)
    if row is None:
        raise ApiError(404, "not_found", "Suggestion not found.")
    if row["status"] != "pending":
        raise ApiError(409, "already_reviewed", "Someone already reviewed this suggestion.")
    return row


async def api_suggestion_approve(request):
    guild, _level = await _guild_for(request, "staff")
    uid = _user_id(request)
    suggestion = await _pending_suggestion(request, guild)
    settings = await _settings_or_409(guild)
    _write_guard(uid)
    result = await approve_suggestion(
        bot=request.app["bot"], guild=guild, settings=settings, suggestion=suggestion, reviewer_id=uid,
    )
    return _json({"qotd": serialize_published(result["qotd"]), "dm_delivered": result["dm_delivered"]})


async def api_suggestion_reject(request):
    guild, _level = await _guild_for(request, "staff")
    uid = _user_id(request)
    suggestion = await _pending_suggestion(request, guild)
    body = await _read_json(request)
    _write_guard(uid)
    result = await reject_suggestion(
        bot=request.app["bot"], guild=guild, suggestion=suggestion, reviewer_id=uid, reason=body.get("reason"),
    )
    return _json(result)


async def api_counter_reset(request):
    guild, _level = await _guild_for(request, "owner")
    uid = _user_id(request)
    settings = await _settings_or_409(guild)
    _write_guard(uid)
    await reset_qotd_counter(guild.id)
    _invalidate_guild_cache(guild.id)
    await add_log(
        guild.id,
        action="reset",
        user_id=uid,
        details="Global QOTD counter reset; history and published questions preserved.",
    )
    await record_event(
        guild_id=guild.id,
        interaction_type="dashboard_action",
        name="qotd_counter_reset",
        status="success",
        user_id=uid,
        details="Global QOTD counter reset; history preserved.",
    )
    return _json({"reset": True, "scope": "global", "history_preserved": True})


async def api_logs_reset(request):
    guild, _level = await _guild_for(request, "owner")
    uid = _user_id(request)
    _write_guard(uid)
    deleted = await delete_logs(guild.id)
    # Record the reset only in Audit Logs; the normal Logs remain cleared.
    await record_event(
        guild_id=guild.id,
        interaction_type="dashboard_action",
        name="normal_logs_reset",
        status="success",
        user_id=uid,
        details=f"Deleted {deleted} normal log entries. Audit Logs were not modified.",
    )
    return _json({"deleted": deleted, "audit_logs_preserved": True})


async def api_guild_wipe(request):
    """Destructive: erase ALL data about this guild, keeping /setup config.

    Strictly the Discord guild owner or the bot owner. The dashboard's
    owner-level access (manageable_guilds / MANAGE_GUILD admins) is NOT
    enough for an irreversible wipe."""
    guild, _level = await _guild_for(request, "owner")
    uid = _user_id(request)
    if not can_manage_guild(uid, guild):
        raise ApiError(403, "forbidden", "Only the server owner or the bot owner can wipe server data.")
    _write_guard(uid)
    summary = await wipe_guild_data(guild.id)
    _invalidate_guild_cache(guild.id)
    # Both tables were just emptied for this guild: the new rows are the
    # surviving record that the wipe happened.
    await add_log(
        guild.id,
        action="wipe",
        user_id=uid,
        details="Server data wiped (kept /setup config).",
    )
    await record_event(
        guild_id=guild.id,
        interaction_type="dashboard_action",
        name="server_data_wipe",
        status="success",
        user_id=uid,
        details=f"All server data erased (kept /setup config): {summary}",
    )
    return _json({"wiped": True, "summary": summary})


async def api_creator_wipe_all(request):
    """Destructive: erase ALL data for EVERY server (Quello creator only)."""
    _require_console_access(request)
    uid = _user_id(request)
    if uid != BOT_OWNER_ID:
        raise ApiError(403, "forbidden", "Only the Quello creator can wipe all data.")
    _write_guard(uid)
    totals = await wipe_all_guilds_data()
    await record_event(
        guild_id=None,
        interaction_type="admin_panel",
        name="wipe_all_data",
        status="success",
        user_id=uid,
        details=f"ALL servers' data wiped (kept /setup config; audit preserved): {totals}",
    )
    # Persistent record for the creator: the ephemeral panel toast disappears,
    # the audit row is machine-readable — a DM is the human-readable receipt.
    try:
        owner = request.app["bot"].get_user(BOT_OWNER_ID) or await request.app["bot"].fetch_user(BOT_OWNER_ID)
        if owner is not None:
            parts = ", ".join(f"{table}: {count}" for table, count in totals.items() if count > 0) or "-"
            await owner.send(get_text("en", "wipe_all_owner_dm", summary=parts, guilds=totals.get("guilds", 0)))
    except (disnake.Forbidden, disnake.HTTPException):
        logger.exception("Could not DM the wipe_all_data receipt to the bot owner.")
    return _json({"wiped": True, "totals": totals, "batch_id": totals.get("batch_id")})


async def api_creator_wipe_batches(request):
    """Trash batches available for undo (bot owner only)."""
    _require_console_access(request)
    if _user_id(request) != BOT_OWNER_ID:
        raise ApiError(403, "forbidden", "Only the Quello creator can view or restore wipe batches.")
    return _json({"batches": await list_wipe_batches()})


async def api_creator_undo_wipe(request):
    """Restore a wiped batch from the 7-day trash (bot owner only)."""
    _require_console_access(request)
    if _user_id(request) != BOT_OWNER_ID:
        raise ApiError(403, "forbidden", "Only the Quello creator can restore wipe batches.")
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    batch = body.get("batch")
    if not isinstance(batch, (str, int)) or not str(batch).isdigit():
        raise ApiError(400, "invalid_batch", "batch must be a batch ID number.")
    summary = await undo_wipe_batch(int(batch))
    if summary is None:
        raise ApiError(404, "batch_not_found", "This batch is not in the trash (unknown or older than 7 days).")
    await record_event(
        guild_id=None, interaction_type="admin_panel", name="undo_wipe",
        status="success", user_id=_user_id(request),
        details=f"Wipe batch {batch} restored from dashboard: {summary}",
    )
    return _json({"restored": True, "summary": summary, "batch": int(batch)})


async def api_logs(request):
    guild, _level = await _guild_for(request, "owner")
    limit = _int_query(request, "limit", 25, 1, 50)
    offset = _int_query(request, "offset", 0, 0, 100000)
    action = _text_query(request, "action")
    rows = await get_logs(guild.id, limit=limit, action=action, offset=offset)
    total = await get_logs_count(guild.id, action=action)
    return _json({
        "total": total,
        "items": [
            {
                "id": row["id"],
                "action": row["action"],
                "user_id": _sid(row["user_id"]),
                "user_name": _member_name(guild, row["user_id"]),
                "qotd_number": row["qotd_number"],
                "details": _clip(row["details"], 600),
                "created_at": str(row["created_at"]),
            }
            for row in rows
        ],
    })


async def api_audit(request):
    guild, _level = await _guild_for(request, "owner")
    limit = _int_query(request, "limit", 25, 1, 50)
    offset = _int_query(request, "offset", 0, 0, 100000)
    status = _text_query(request, "status")
    rows = await get_audit_logs(guild.id, limit=limit, offset=offset, status=status)
    total = await get_audit_logs_count(guild.id, status=status)
    return _json({
        "total": total,
        "items": [
            {
                "id": row["id"],
                "type": row["interaction_type"],
                "name": row["name"],
                "status": row["status"],
                "user_id": _sid(row["user_id"]),
                "user_name": _member_name(guild, row["user_id"]),
                "channel_id": _sid(row["channel_id"]),
                "details": _clip(row["details"], 600),
                "created_at": str(row["created_at"]),
            }
            for row in rows
        ],
    })


async def api_schedule_get(request):
    guild, _level = await _guild_for(request, "owner")
    schedule = await get_schedule(guild.id)
    return _json({"schedule": {"enabled": bool(schedule.get("enabled")), "time": schedule.get("local_time", "10:00"), "timezone": schedule.get("timezone", "UTC"), "interval_hours": int(schedule.get("interval_hours") or 24), "retry_interval_minutes": 5, "retry_window_minutes": 60}})


async def api_schedule_patch(request):
    guild, _level = await _guild_for(request, "owner")
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    if not isinstance(body, dict) or set(body) - {"enabled", "time", "timezone", "interval_hours"}:
        raise ApiError(400, "invalid_schedule", "Only enabled, time, timezone and interval_hours can be changed.")
    if "enabled" in body and not isinstance(body["enabled"], bool):
        raise ApiError(400, "invalid_schedule", "enabled must be true or false.")
    if "interval_hours" in body and (isinstance(body["interval_hours"], bool) or body["interval_hours"] not in (1, 6, 12, 24)):
        raise ApiError(400, "invalid_schedule", "interval_hours must be 1, 6, 12 or 24.")
    if body.get("enabled") is True and await get_settings(guild.id) is None:
        raise ApiError(409, "not_configured", "Complete the server's initial QOTD setup before enabling Scheduled QOTD.")
    try:
        updated = await save_schedule(guild.id, enabled=body.get("enabled"), local_time=body.get("time"), timezone_name=body.get("timezone"), interval_hours=body.get("interval_hours"), configured_by_user_id=_user_id(request))
    except ValueError as exc:
        raise ApiError(400, "invalid_schedule", str(exc)) from None
    await record_event(guild_id=guild.id, interaction_type="scheduled_qotd", name="settings_updated", status="success", user_id=_user_id(request), details=f"enabled={updated['enabled']}; time={updated['local_time']}; timezone={updated['timezone']}; interval_hours={updated['interval_hours']} (Dashboard)")
    return _json({"schedule": {"enabled": bool(updated["enabled"]), "time": updated["local_time"], "timezone": updated["timezone"], "interval_hours": int(updated.get("interval_hours") or 24), "retry_interval_minutes": 5, "retry_window_minutes": 60}})


async def api_leaderboard(request):
    guild, _level = await _guild_for(request, "view")
    cache_key = "g{}:leaderboard".format(guild.id)
    cached = _read_cache_get(cache_key)
    if cached is not None:
        return _json(cached)
    creators = await get_qotd_leaderboard(guild.id, limit=10)
    responders = await get_qotd_responder_leaderboard(guild.id, limit=10)

    async def serialize(rows, user_key, count_key):
        result = []
        for row in rows:
            user_id = int(row[user_key])
            profile = await _discord_user_card_data(request.app["bot"], user_id, guild)
            result.append({
                "user_id": str(user_id),
                "user_name": _member_name(guild, user_id) or profile["name"],
                "avatar": profile["avatar"],
                "banner": profile["banner"],
                "count": int(row[count_key]),
            })
        return result

    payload = {
        "creators": await serialize(creators, "author_id", "questions"),
        "responders": await serialize(responders, "user_id", "answers"),
    }
    return _json(_read_cache_put(cache_key, payload))


async def _ensure_profile_storage():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS user_achievements (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL, achievement_key TEXT NOT NULL,
            unlocked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(guild_id,user_id,achievement_key)
        )""")
        await db.commit()


async def api_profile(request):
    """Return the authenticated user's own global profile; profiles are not public."""
    user_id = _user_id(request)
    await _ensure_profile_storage()
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT COUNT(*) FROM qotd WHERE author_id=?", (user_id,))
        questions = int((await cur.fetchone())[0] or 0)
        cur = await db.execute("SELECT COUNT(*) FROM qotd_answers WHERE user_id=?", (user_id,))
        answers = int((await cur.fetchone())[0] or 0)
        cur = await db.execute("""SELECT achievement_key, MIN(unlocked_at) AS unlocked_at
            FROM user_achievements WHERE user_id=? GROUP BY achievement_key
            ORDER BY unlocked_at ASC""", (user_id,))
        achievements = _sort_achievement_rows([dict(row) for row in await cur.fetchall()])
    bot = request.app["bot"]
    user = bot.get_user(user_id)
    if user is None or user_banner_url(user) is None:
        try:
            fetched_user = await bot.fetch_user(user_id)
            if fetched_user is not None:
                user = fetched_user
        except Exception:
            pass
    if user is None:
        display_name, avatar, banner = f"User {user_id}", None, None
    else:
        display_name = getattr(user, "global_name", None) or user.name
        avatar = user.display_avatar.url
        banner = user_banner_url(user)
    return _json({
        "user_id": str(user_id), "display_name": display_name, "avatar": avatar, "banner": banner,
        "stats": {"answers": answers, "questions": questions, "achievements": len(achievements)},
        "achievements": achievements,
        "scope": "global",
    })

# ---------------------------------------------------------------------------
# Achievements: public catalogue, banner assets and personal website progress
# ---------------------------------------------------------------------------
ACHIEVEMENT_ASSETS_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "assets", "achievements"
)
# Profile achievement chips read worst-to-best (rarity first, key second).
_ACH_RARITY_RANK = {"common": 0, "uncommon": 1, "rare": 2, "epic": 3, "legendary": 4}


def _sort_achievement_rows(rows):
    rows.sort(
        key=lambda row: (
            _ACH_RARITY_RANK.get(
                (_ACH_BY_KEY.get(row.get("achievement_key"), {}) or {}).get("rarity"), 5
            ),
            row.get("achievement_key", ""),
        )
    )
    return rows
_BANNER_FILE_PATTERN = re.compile(r"^[a-z0-9_]+(-locked)?\.png$")


async def api_achievements_catalog(request):
    """Public read-only endpoint: the free built-in achievement catalogue.

    Names and descriptions are returned in every supported language so the
    website can localize them client-side without a new API round trip.
    """
    catalog = []
    for achievement in ACHIEVEMENTS:
        catalog.append({
            "key": achievement["key"],
            "category": achievement["category"],
            "rarity": achievement["rarity"],
            "target": achievement["target"],
            "names": dict(achievement["names"]),
            "descriptions": dict(achievement["descriptions"]),
            "banner": f"/assets/achievements/{achievement['key']}.png",
            "banner_locked": f"/assets/achievements/{achievement['key']}-locked.png",
        })
    return _json({
        "categories": CATEGORY_NAMES,
        "rarities": RARITY_NAMES,
        "achievements": catalog,
    })


async def _achievement_streak(user_id):
    """Global answer streak: consecutive UTC days with at least one answer."""
    async with aiosqlite.connect(DATABASE) as db:
        cur = await db.execute(
            "SELECT DISTINCT date(created_at) AS answer_date FROM qotd_answers "
            "WHERE user_id=? AND created_at IS NOT NULL ORDER BY answer_date DESC",
            (int(user_id),),
        )
        dates = []
        for row in await cur.fetchall():
            try:
                dates.append(date.fromisoformat(row[0]))
            except (TypeError, ValueError):
                continue
    today = datetime.now(timezone.utc).date()
    streak = 0
    if dates and dates[0] >= today - timedelta(days=1):
        expected = dates[0]
        for activity_date in dates:
            if activity_date != expected:
                break
            streak += 1
            expected -= timedelta(days=1)
    return streak


async def api_profile_achievements(request):
    """Return the signed-in user's own global achievement progress."""
    user_id = _user_id(request)
    await _ensure_profile_storage()
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT COUNT(*) FROM qotd_answers WHERE user_id=?", (user_id,))
        answers = int((await cur.fetchone())[0] or 0)
        cur = await db.execute(
            """SELECT COUNT(DISTINCT qotd.category_id)
            FROM qotd_answers INNER JOIN qotd ON qotd.id=qotd_answers.qotd_id
            WHERE qotd_answers.user_id=? AND qotd.category_id IS NOT NULL""",
            (user_id,),
        )
        categories = int((await cur.fetchone())[0] or 0)
        cur = await db.execute(
            """SELECT achievement_key, MIN(unlocked_at) AS unlocked_at
            FROM user_achievements WHERE user_id=? GROUP BY achievement_key""",
            (user_id,),
        )
        unlocks = {row["achievement_key"]: row["unlocked_at"] for row in await cur.fetchall()}
    metrics = {
        "answers": answers,
        "streak": await _achievement_streak(user_id),
        "categories": categories,
    }
    progress = []
    for achievement in ACHIEVEMENTS:
        key = achievement["key"]
        metric = achievement["metric"]
        target = achievement["target"]
        if metric == "unlocked":
            current = len(unlocks) - (1 if key in unlocks else 0)
        else:
            current = metrics.get(metric, 0)
        progress.append({
            "key": key,
            "category": achievement["category"],
            "rarity": achievement["rarity"],
            "target": target,
            "current": current,
            "unlocked": key in unlocks,
            "unlocked_at": unlocks.get(key),
            "active": target is not None,
        })
    return _json({
        "metrics": metrics,
        "unlocked": sorted(unlocks),
        "progress": progress,
        "scope": "global",
    })


async def api_achievement_banner(request):
    """Serve a generated achievement banner PNG (unlocked and locked variants)."""
    filename = request.match_info["filename"]
    if not _BANNER_FILE_PATTERN.fullmatch(filename):
        raise ApiError(404, "not_found", "Unknown achievement banner.")
    path = os.path.join(ACHIEVEMENT_ASSETS_DIR, filename)
    if not os.path.isfile(path):
        raise ApiError(404, "not_found", "Unknown achievement banner.")
    with open(path, "rb") as handle:
        payload = handle.read()
    return web.Response(
        body=payload,
        content_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )


# ---------------------------------------------------------------------------
# Public profiles: opt-in privacy settings and a read-only public endpoint
# ---------------------------------------------------------------------------
PUBLIC_PROFILE_CACHE_TTL = 300
PUBLIC_PROFILE_CACHE = {}

PROFILE_PRIVACY_FIELDS = (
    "is_public", "show_answers", "show_questions", "show_achievements",
    "show_identity", "show_avatar_banner", "show_stats", "show_activity",
    "leaderboard_opt_out",
)


async def _ensure_profile_settings_storage():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS user_profile_settings (
            user_id INTEGER PRIMARY KEY,
            is_public INTEGER NOT NULL DEFAULT 0,
            show_answers INTEGER NOT NULL DEFAULT 1,
            show_questions INTEGER NOT NULL DEFAULT 1,
            show_achievements INTEGER NOT NULL DEFAULT 1,
            show_identity INTEGER NOT NULL DEFAULT 1,
            show_avatar_banner INTEGER NOT NULL DEFAULT 1,
            show_stats INTEGER NOT NULL DEFAULT 1,
            show_activity INTEGER NOT NULL DEFAULT 1,
            leaderboard_opt_out INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        # TZ 4.6: independent privacy toggles (migrate pre-existing tables).
        cursor = await db.execute("PRAGMA table_info(user_profile_settings)")
        _ups_cols = {row[1] for row in await cursor.fetchall()}
        for _col in ("show_identity", "show_avatar_banner", "show_stats",
                     "show_activity", "leaderboard_opt_out"):
            if _col not in _ups_cols:
                await db.execute(f"ALTER TABLE user_profile_settings ADD COLUMN {_col} INTEGER NOT NULL DEFAULT {0 if _col == 'leaderboard_opt_out' else 1}")
        await db.commit()


def _profile_settings_defaults():
    return {
        "is_public": False, "show_answers": True, "show_questions": True,
        "show_achievements": True, "show_identity": True, "show_avatar_banner": True,
        "show_stats": True, "show_activity": True, "leaderboard_opt_out": False,
    }


async def _load_profile_settings(user_id):
    await _ensure_profile_settings_storage()
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT " + ", ".join(PROFILE_PRIVACY_FIELDS) +
            " FROM user_profile_settings WHERE user_id=?",
            (int(user_id),),
        )
        row = await cur.fetchone()
    settings = _profile_settings_defaults()
    if row is not None:
        settings.update({key: bool(row[key]) for key in PROFILE_PRIVACY_FIELDS})
    return settings


async def _save_profile_settings(user_id, settings):
    await _ensure_profile_settings_storage()
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute(
            "INSERT INTO user_profile_settings (user_id, "
            + ", ".join(PROFILE_PRIVACY_FIELDS) + ") VALUES ("
            + ",".join("?" * (len(PROFILE_PRIVACY_FIELDS) + 1)) + ") "
            + "ON CONFLICT(user_id) DO UPDATE SET "
            + ", ".join(f"{key}=excluded.{key}" for key in PROFILE_PRIVACY_FIELDS)
            + ", updated_at=CURRENT_TIMESTAMP",
            (int(user_id),) + tuple(int(bool(settings[key])) for key in PROFILE_PRIVACY_FIELDS),
        )
        await db.commit()
    PUBLIC_PROFILE_CACHE.pop(int(user_id), None)
    PORTAL_CACHE.clear()


def _profile_page_url(user_id) -> str:
    return f"{DASHBOARD_SITE_URL}/profile.html?u={int(user_id)}"


async def api_profile_privacy(request):
    """GET/PATCH the signed-in user's own public-profile privacy settings."""
    user_id = _user_id(request)
    await _ensure_profile_settings_storage()
    if request.method == "GET":
        settings = await _load_profile_settings(user_id)
        return _json({
            "settings": settings,
            "profile_url": _profile_page_url(user_id) if settings["is_public"] else None,
        })
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    if not isinstance(body, dict) or not body or any(
        key not in PROFILE_PRIVACY_FIELDS or not isinstance(body[key], bool) for key in body
    ):
        raise ApiError(400, "invalid_privacy", "Every provided privacy flag must be a boolean.")
    settings = await _load_profile_settings(user_id)
    settings.update({key: bool(body[key]) for key in body})
    await _save_profile_settings(user_id, settings)
    return _json({
        "settings": settings,
        "profile_url": _profile_page_url(user_id) if settings["is_public"] else None,
    })


async def api_profile_answers(request):
    """Own answer archive (TZ 4.8): question, answer text, date, server, category."""
    user_id = _user_id(request)
    try:
        page = max(1, int(request.query.get("page", "1")))
        per_page = min(50, max(1, int(request.query.get("per_page", "20"))))
    except ValueError:
        raise ApiError(400, "invalid_paging", "page and per_page must be integers.") from None
    query = request.query.get("q") or None
    if query and len(query) > 100:
        query = query[:100]
    return _json(await _profile_answer_archive(user_id, page=page, per_page=per_page, query=query))


async def api_profile_activity(request):
    """Own activity summary (TZ 5): totals, streaks, active days, daily graph."""
    user_id = int(_user_id(request))
    try:
        days = min(365, max(7, int(request.query.get("days", "30"))))
    except ValueError:
        raise ApiError(400, "invalid_days", "days must be an integer.") from None
    return _json(await _profile_activity_summary(user_id, days=days))


async def _public_profile_data(user_id):
    """Build the opt-in public profile payload, cached briefly per user."""
    now = time.monotonic()
    cached = PUBLIC_PROFILE_CACHE.get(int(user_id))
    if cached is not None and now - cached[0] < PUBLIC_PROFILE_CACHE_TTL:
        return cached[1]
    settings = await _load_profile_settings(user_id)
    if not settings["is_public"]:
        raise ApiError(404, "profile_private", "This profile is private.")
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        stats = {}
        if settings["show_stats"]:
            if settings["show_answers"]:
                cur = await db.execute("SELECT COUNT(*) FROM qotd_answers WHERE user_id=?", (int(user_id),))
                stats["answers"] = int((await cur.fetchone())[0] or 0)
            if settings["show_questions"]:
                cur = await db.execute("SELECT COUNT(*) FROM qotd WHERE author_id=?", (int(user_id),))
                stats["questions"] = int((await cur.fetchone())[0] or 0)
        achievements = []
        if settings["show_achievements"]:
            await _ensure_profile_storage()
            cur = await db.execute(
                """SELECT achievement_key, MIN(unlocked_at) AS unlocked_at
                FROM user_achievements WHERE user_id=? GROUP BY achievement_key
                ORDER BY unlocked_at ASC""",
                (int(user_id),),
            )
            achievements = _sort_achievement_rows([dict(row) for row in await cur.fetchall()])
            stats["achievements"] = len(achievements)
    payload = {
        "user_id": str(int(user_id)),
        "stats": stats,
        "achievements": achievements,
        "scope": "public",
    }
    # Unified Profile sections (TZ 4.4-4.6): activity and the answer archive are
    # included in the public payload only while their toggles allow it.
    if settings["show_activity"]:
        payload["activity"] = await _profile_activity_summary(int(user_id))
    if settings["show_answers"]:
        payload["answers"] = await _profile_answer_archive(int(user_id), page=1, per_page=10)
    PUBLIC_PROFILE_CACHE[int(user_id)] = (now, payload)
    return payload


async def _profile_activity_summary(user_id, days=30):
    """Real answer-activity summary used by both private and public profiles."""
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT COUNT(*) FROM qotd_answers WHERE user_id=?", (user_id,))
        total = int((await cur.fetchone())[0] or 0)
        cur = await db.execute(
            "SELECT COUNT(*) FROM qotd_answers WHERE user_id=? AND created_at >= datetime('now', ?)",
            (user_id, f"-{int(days)} days"),
        )
        window = int((await cur.fetchone())[0] or 0)
        cur = await db.execute(
            """SELECT date(created_at) AS d, COUNT(*) AS n
               FROM qotd_answers
               WHERE user_id=? AND created_at >= datetime('now', ?)
               GROUP BY date(created_at) ORDER BY d ASC""",
            (user_id, f"-{int(days)} days"),
        )
        daily = [{"date": row["d"], "answers": int(row["n"])} for row in await cur.fetchall()]
        cur = await db.execute(
            "SELECT COUNT(DISTINCT date(created_at)) FROM qotd_answers WHERE user_id=? AND created_at >= datetime('now', ?)",
            (user_id, f"-{int(days)} days"),
        )
        active_days = int((await cur.fetchone())[0] or 0)
        cur = await db.execute(
            """WITH ds AS (
                SELECT DISTINCT date(created_at) AS d FROM qotd_answers
                WHERE user_id=? AND created_at IS NOT NULL
            ), seq AS (
                SELECT d, ROW_NUMBER() OVER (ORDER BY d DESC) AS rn FROM ds
            ), islands AS (
                SELECT d, CAST(julianday(d) AS INTEGER) + rn AS island FROM seq
            ), st AS (
                SELECT island, COUNT(*) AS streak FROM islands GROUP BY island
            )
            SELECT MAX(CASE WHEN d >= date('now', '-1 day') THEN streak END) AS current_streak,
                   MAX(streak) AS max_streak
            FROM st JOIN islands USING(island) JOIN seq USING(d)""",
            (user_id,),
        )
        row = await cur.fetchone()
    return {
        "total_answers": total,
        "window_answers": window,
        "active_days": active_days,
        "current_streak": int(row["current_streak"] or 0) if row else 0,
        "max_streak": int(row["max_streak"] or 0) if row else 0,
        "daily": daily,
        "days": int(days),
    }


async def _profile_answer_archive(user_id, page=1, per_page=20, query=None):
    """Own answer archive rows (TZ 4.8): question, answer, date, server, link.

    ``query`` filters rows by a case-insensitive substring of the question or
    the answer text (full-text-lite search over the archive).
    """
    page = max(1, int(page))
    per_page = min(50, max(1, int(per_page)))
    offset = (page - 1) * per_page
    like = None
    if query:
        term = str(query).strip()
        if term:
            like = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        conditions = "m.user_id = ?"
        params = [int(user_id)]
        if like:
            conditions += " AND (q.question LIKE ? ESCAPE '\\' OR m.content LIKE ? ESCAPE '\\')"
            params += [like, like]
        cur = await db.execute(
            """SELECT m.content AS answer, q.question, m.created_at,
                      m.guild_id, m.qotd_id, m.message_id, q.language,
                      q.channel_id AS channel_id
               FROM qotd_answer_messages m
               LEFT JOIN qotd q
                 ON q.id = m.qotd_id AND q.guild_id = m.guild_id
               WHERE {conditions}
               ORDER BY m.created_at DESC, m.id DESC
               LIMIT ? OFFSET ?""".format(conditions=conditions),
            (*params, per_page + 1, offset),
        )
        rows = [dict(row) for row in await cur.fetchall()]
    has_more = len(rows) > per_page
    rows = rows[:per_page]
    items = []
    for row in rows:
        link = None
        if row["guild_id"] and row["channel_id"] and row["message_id"]:
            link = "https://discord.com/channels/{}/{}/{}".format(
                int(row["guild_id"]), int(row["channel_id"]), int(row["message_id"])
            )
        items.append({
            "answer": row["answer"],
            "question": row["question"],
            "date": row["created_at"],
            "guild_id": str(row["guild_id"]) if row["guild_id"] else None,
            "language": row["language"],
            "message_url": link,
        })
    return {"items": items, "page": page, "has_more": has_more}


async def api_public_profile(request):
    """Public read-only profile for users who opted in (?u=<user_id> on the site)."""
    raw = request.match_info["user_id"]
    if not re.fullmatch(r"[0-9]{5,22}", raw):
        raise ApiError(400, "invalid_user", "Invalid user id.")
    payload = dict(await _public_profile_data(int(raw)))
    privacy = await _load_profile_settings(int(raw))
    if not privacy["show_identity"]:
        payload["display_name"] = "Quello member"
    if not privacy["show_avatar_banner"]:
        payload["avatar"] = None
        payload["banner"] = None
    bot = request.app["bot"]
    user = bot.get_user(int(raw))
    if user is None:
        try:
            user = await bot.fetch_user(int(raw))
        except (disnake.NotFound, disnake.Forbidden, disnake.HTTPException):
            user = None
    if user is None:
        if not privacy["show_identity"]:
            payload["display_name"] = "Quello member"
        if not privacy["show_avatar_banner"]:
            payload["avatar"] = None
            payload["banner"] = None
    else:
        # Privacy toggles must survive the live Discord lookup: never
        # overwrite masked fields with real identity data (TZ 4.4).
        if privacy["show_identity"]:
            payload["display_name"] = getattr(user, "global_name", None) or user.name
        if privacy["show_avatar_banner"]:
            payload["avatar"] = user.display_avatar.url
            payload["banner"] = user_banner_url(user)
    return _json(payload)


# ---------------------------------------------------------------------------
# Admin Panel: force leave (Bot Owner / Team Owner / Team Admin only)
# ---------------------------------------------------------------------------
_FORCE_LEAVE_ROLES = frozenset({"bot_owner", "owner", "admin"})


async def api_creator_servers(request):
    """All servers the bot is currently a member of, for the Admin Panel."""
    _require_console_access(request)
    bot = request.app["bot"]
    servers = [
        {
            "id": str(guild.id),
            "name": guild.name,
            "member_count": getattr(guild, "member_count", None) or 0,
        }
        for guild in bot.guilds
    ]
    servers.sort(key=lambda item: item["name"].lower())
    return _json({"servers": servers, "total": len(servers)})


async def api_creator_force_leave(request):
    """Announce the reason in the server's QOTD channel and remove the bot."""
    _require_console_access(request)
    if request.get("developer_team_role") not in _FORCE_LEAVE_ROLES:
        raise ApiError(403, "forbidden", "Only the Bot Owner, Team Owner or Team Admin can remove the bot from servers.")
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    raw_server_id = body.get("server_id")
    reason = str(body.get("reason") or "").strip()
    if isinstance(raw_server_id, bool) or raw_server_id is None:
        raise ApiError(400, "invalid_server", "A valid server ID is required.")
    try:
        server_id = int(str(raw_server_id))
    except (TypeError, ValueError):
        raise ApiError(400, "invalid_server", "A valid server ID is required.") from None
    if server_id < 1:
        raise ApiError(400, "invalid_server", "A valid server ID is required.")
    if not 3 <= len(reason) <= 300:
        raise ApiError(400, "invalid_reason", "The reason must be 3–300 characters.")
    bot = request.app["bot"]
    guild = bot.get_guild(server_id)
    if guild is None:
        raise ApiError(404, "guild_not_found", "Quello is not a member of that server.")
    await record_event(
        guild_id=guild.id, interaction_type="admin_panel", name="force_leave",
        status="success", user_id=_user_id(request),
        details=f"Bot left the server via Admin Panel; role={request.get('developer_team_role')}; reason={reason[:200]}",
    )
    from commands.force_leave import announce_and_leave

    result = await announce_and_leave(bot, guild, reason)
    return _json({
        "ok": True,
        "announced": result["channel"],
        "owner_notified": result["owner"],
        "guild": guild.name,
    })


CREATOR_PUBLIC_CACHE = {"at": 0.0, "data": None}
CREATOR_PUBLIC_CACHE_TTL = 600


async def api_public_creator(request):
    """Public read-only endpoint: the bot owner's current Discord avatar for the About Creator page.

    Returns only a public CDN avatar URL and display name (no ids, tokens or private data).
    Cached for a few minutes so Discord is not queried on every page view.
    """
    now = time.monotonic()
    cached = CREATOR_PUBLIC_CACHE["data"]
    if cached is not None and now - CREATOR_PUBLIC_CACHE["at"] < CREATOR_PUBLIC_CACHE_TTL:
        return _json(cached)
    bot = request.app["bot"]
    user = bot.get_user(BOT_OWNER_ID)
    if user is None:
        try:
            user = await bot.fetch_user(BOT_OWNER_ID)
        except (disnake.NotFound, disnake.Forbidden, disnake.HTTPException):
            user = None
    if user is None:
        if cached is not None:
            return _json(cached)
        return _json({"avatar": None, "name": None})
    avatar = user.display_avatar
    data = {
        "avatar": str(avatar.with_size(256).url) if avatar else None,
        "name": getattr(user, "global_name", None) or getattr(user, "name", None),
    }
    CREATOR_PUBLIC_CACHE.update(at=now, data=data)
    return _json(data)


async def api_public_global_leaderboard(request):
    """Public read-only endpoint for the cross-server Quello leaderboard."""
    bot = request.app["bot"]
    creators = await get_global_qotd_creator_leaderboard(limit=10)
    responders = await get_global_qotd_responder_leaderboard(limit=10)
    streaks = await get_global_qotd_streak_leaderboard(limit=10)

    user_ids = {
        int(row["author_id"]) for row in creators
    } | {
        int(row["user_id"]) for row in responders
    } | {
        int(row["user_id"]) for row in streaks
    }
    users = {}
    now = time.monotonic()
    for key, (cached_at, _profile) in list(GLOBAL_LEADERBOARD_USER_CACHE.items()):
        if now - cached_at >= GLOBAL_LEADERBOARD_USER_CACHE_TTL:
            GLOBAL_LEADERBOARD_USER_CACHE.pop(key, None)
    for user_id in user_ids:
        cache_key = str(user_id)
        cached = GLOBAL_LEADERBOARD_USER_CACHE.get(cache_key)
        if cached and now - cached[0] < GLOBAL_LEADERBOARD_USER_CACHE_TTL:
            users[cache_key] = cached[1]
            continue

        user = bot.get_user(user_id)
        if user is None:
            for guild in bot.guilds:
                user = guild.get_member(user_id)
                if user is not None:
                    break
        if user is None:
            try:
                user = await bot.fetch_user(user_id)
            except (disnake.NotFound, disnake.Forbidden, disnake.HTTPException):
                user = None
        if user is not None:
            profile = {
                "name": getattr(user, "global_name", None) or user.name,
                "avatar": str(user.display_avatar.url),
                "banner": user_banner_url(user),
            }
        else:
            profile = {"name": f"Discord user {user_id}", "avatar": None, "banner": None}
        GLOBAL_LEADERBOARD_USER_CACHE[cache_key] = (now, profile)
        users[cache_key] = profile

    def serialize(rows, user_key, value_key):
        return [
            {
                "user_id": str(row[user_key]),
                "name": users[str(int(row[user_key]))]["name"],
                "avatar": users[str(int(row[user_key]))]["avatar"],
                "banner": users[str(int(row[user_key]))].get("banner"),
                "value": int(row[value_key]),
            }
            for row in rows
        ]

    return _json({
        "creators": serialize(creators, "author_id", "questions"),
        "responders": serialize(responders, "user_id", "answers"),
        "streaks": serialize(streaks, "user_id", "streak"),
        "scope": "all_servers",
        "updated_at": int(time.time()),
    })


async def api_statistics(request):
    guild, _level = await _guild_for(request, "view")
    settings = await get_settings(guild.id)
    language = settings["bot_language"] if settings and settings["bot_language"] in LANGUAGES else "en"
    cache_key = "g{}:stats:{}".format(guild.id, language)
    cached = _read_cache_get(cache_key)
    if cached is not None:
        return _json(cached)
    statistics = await get_qotd_stats_for_language(guild.id, language)
    return _json(_read_cache_put(cache_key, {"language": language, "statistics": statistics}))


# ---------------------------------------------------------------------------
# Admin Panel Owner Actions endpoints.
# ---------------------------------------------------------------------------

STARTED_AT = time.monotonic()
# Owner-controlled operational state, mirrored in SQLite so the bot process,
# the scheduler and this API always agree and the state survives restarts.
# Session records are created on OAuth login and expire with their signed tokens.
TECHNICAL_WORK = {"enabled": False, "reason": "", "ends_at": None, "updated_at": None}
TECHNICAL_WORK_MAX_MINUTES = 7 * 24 * 60
ACTIVE_DASHBOARD_SESSIONS = {}


def _technical_work_expired(state, now=None):
    now = int(time.time()) if now is None else int(now)
    try:
        ends_at = int(state.get("ends_at") or 0)
    except (TypeError, ValueError):
        ends_at = 0
    return bool(state.get("enabled")) and 0 < ends_at <= now


TW_STATE_MIN_READ_INTERVAL = 5.0  # seconds between SQLite reads of the state
_TW_LAST_DB_READ = {"at": 0.0}


async def refresh_technical_work_state(force=False):
    """Sync the in-memory state from SQLite and end an expired window.

    Never raises for a storage hiccup: the last known in-memory state is kept
    so a transient database error cannot take the whole API down. The DB read
    happens at most once per TW_STATE_MIN_READ_INTERVAL — require_setup calls
    this on EVERY interaction and must not spend the 3-second ack window on
    storage I/O. Commands that CHANGE the state call this with force=True.
    """
    now = time.monotonic()
    if not force and now - _TW_LAST_DB_READ["at"] < TW_STATE_MIN_READ_INTERVAL:
        return dict(TECHNICAL_WORK)
    try:
        persisted = await get_global_state("technical_work", None)
        _TW_LAST_DB_READ["at"] = time.monotonic()
    except Exception:
        logger.exception("Could not read Technical Work Mode state; using the in-memory copy.")
        persisted = None
    if isinstance(persisted, dict):
        TECHNICAL_WORK.update({key: persisted[key] for key in TECHNICAL_WORK if key in persisted})
    if _technical_work_expired(TECHNICAL_WORK):
        TECHNICAL_WORK.update(enabled=False, reason="", ends_at=None, updated_at=int(time.time()))
        try:
            await set_global_state("technical_work", TECHNICAL_WORK)
        except Exception:
            logger.exception("Could not persist the end of Technical Work Mode.")
    return dict(TECHNICAL_WORK)


# Name used by bot.py at start-up and in its command check.
load_technical_work_state = refresh_technical_work_state


def _public_technical_work():
    """The part of Technical Work Mode every signed-in user may see."""
    return {key: TECHNICAL_WORK.get(key) for key in ("enabled", "reason", "ends_at")}


def _require_console_access(request):
    """Admin Panel: Bot Owner, verified Team Owner, accepted Team Admin or Developer."""
    role = request.get("developer_team_role")
    if _user_id(request) != BOT_OWNER_ID and not has_console_access(role):
        raise ApiError(
            403, "forbidden",
            "Admin Panel access requires the Bot Owner, Developer Team Owner, Admin or Developer role.",
        )


async def api_creator_overview(request):
    _require_console_access(request)
    bot = request.app["bot"]
    ready = bot.is_ready()
    latency = bot.latency
    latency_ms = round(latency * 1000) if ready and latency == latency and latency != float("inf") else None
    return _json({
        "access_role": request.get("developer_team_role"),
        "version": APP_VERSION,
        "api_uptime_seconds": int(time.monotonic() - STARTED_AT),
        "bot": {
            "ready": ready,
            "name": str(bot.user) if bot.user else "Quello",
            "guild_count": len(bot.guilds),
            "latency_ms": latency_ms,
        },
        "features": {"passkey": False, "totp": False},
    })


async def _schedule_report(bot):
    """Scheduler state of every server with auto-QOTD enabled, plus its latest errors."""
    items = []
    for guild in list(bot.guilds):
        schedule = await get_schedule(guild.id)
        if not schedule.get("enabled"):
            continue
        rows = await get_audit_logs(guild.id, limit=10, offset=0, status="error")
        errors = [
            {"name": row["name"], "details": _clip(row["details"], 300), "created_at": str(row["created_at"])}
            for row in rows if row["interaction_type"] == "scheduled_qotd"
        ][:3]
        settings = await get_settings(guild.id)
        items.append({
            "guild": guild.name,
            "next_run_at": schedule.get("next_run_at"),
            "interval_hours": schedule.get("interval_hours"),
            "retry_count": schedule.get("retry_count"),
            "attempt_started_at": schedule.get("attempt_started_at"),
            "has_pending_question": bool(schedule.get("pending_question")),
            "configured": settings is not None,
            "maintenance": bool(settings["maintenance_enabled"]) if settings else None,
            "lock": bool(settings["lock_enabled"]) if settings else None,
            "errors": errors,
        })
    return {
        "llm_key_configured": bool(GROQ_API_KEY),
        "llm_host": urlsplit(LLM_API_URL).netloc,
        "guilds": items,
    }


async def api_creator_diagnostics(request):
    _require_console_access(request)
    bot = request.app["bot"]
    result = {"ok": True, "checks": {}}

    async def run(name, coro):
        try:
            result["checks"][name] = {"ok": True, "data": await coro}
        except Exception as error:  # a failing check must not break the endpoint
            logger.exception("Admin Panel diagnostics check failed: %s", name)
            result["checks"][name] = {"ok": False, "error": type(error).__name__}
            result["ok"] = False

    result["checks"]["gateway"] = {"ok": bot.is_ready(), "guilds": len(bot.guilds)}
    if not bot.is_ready():
        result["ok"] = False
    await run("database", database_health_check())
    await run("backup", get_database_backup_status())
    await run("audit_worker", get_audit_worker_status_async())
    await run("schedules", _schedule_report(bot))
    return _json(result)


async def api_creator_technical_work(request):
    _require_console_access(request)
    if request.method == "GET":
        return _json({"technical_work": await refresh_technical_work_state(), "server_time": int(time.time())})
    body = await _read_json(request)
    enabled = body.get("enabled")
    if not isinstance(enabled, bool):
        raise ApiError(400, "invalid_state", "enabled must be a boolean.")
    now = int(time.time())
    reason = str(body.get("reason") or "").strip()[:300]
    ends_at = None
    if enabled:
        if not reason:
            raise ApiError(400, "reason_required", "A reason is required when enabling technical work.")
        duration = body.get("duration_minutes")
        raw_end = body.get("ends_at")
        if duration not in (None, ""):
            try:
                if isinstance(duration, bool):
                    raise ValueError
                minutes = int(duration)
            except (TypeError, ValueError):
                raise ApiError(400, "invalid_duration", "duration_minutes must be a whole number of minutes.") from None
            if minutes < 1 or minutes > TECHNICAL_WORK_MAX_MINUTES:
                raise ApiError(400, "invalid_duration", "Duration must be between 1 minute and 7 days.")
            ends_at = now + minutes * 60
        elif raw_end not in (None, ""):
            try:
                if isinstance(raw_end, bool):
                    raise ValueError
                ends_at = int(raw_end)
            except (TypeError, ValueError):
                raise ApiError(400, "invalid_end_time", "ends_at must be a Unix timestamp.") from None
            if ends_at > 10**11:  # a JavaScript timestamp in milliseconds
                ends_at //= 1000
            if ends_at <= now or ends_at > now + TECHNICAL_WORK_MAX_MINUTES * 60:
                raise ApiError(400, "invalid_end_time", "End time must be within the next seven days.")
    TECHNICAL_WORK.update(enabled=enabled, reason=reason if enabled else "", ends_at=ends_at, updated_at=now)
    await set_global_state("technical_work", TECHNICAL_WORK)
    logger.info(
        "Technical Work Mode %s by user %s (role %s).",
        "enabled" if enabled else "disabled", _user_id(request), request.get("developer_team_role"),
    )
    return _json({"technical_work": dict(TECHNICAL_WORK), "server_time": now})


async def api_me_sessions(request):
    """End ALL Dashboard sessions of the signed-in user (including this one).

    Only the caller's own sessions are touched; no console access is required.
    Idempotent: ending when nothing is active is not an error.
    """
    user_id = str(_user_id(request))
    ended = await revoke_dashboard_sessions_for_user(user_id)
    for key in [k for k, v in ACTIVE_DASHBOARD_SESSIONS.items() if str(v.get("uid")) == user_id]:
        ACTIVE_DASHBOARD_SESSIONS.pop(key, None)
    logger.info("User %s ended their own Dashboard sessions: %s.", user_id, ended)
    return _json({"revoked": ended > 0, "ended": ended})


async def api_creator_sessions(request):
    """List active Dashboard sessions, or end one session / all sessions of a user.

    Ending is idempotent: a session that already ended (or expired) is not an
    error, so a double click or a stale list never shows a false failure.
    """
    _require_console_access(request)
    now = int(time.time())
    if request.method == "GET":
        sessions = await list_dashboard_sessions(now)
        ACTIVE_DASHBOARD_SESSIONS.clear()
        ACTIVE_DASHBOARD_SESSIONS.update({item["sid"]: item for item in sessions})
        current = request["user"].get("sid")
        for item in sessions:
            item["current"] = item["sid"] == current
        return _json({"sessions": sessions})
    body = await _read_json(request)
    sid = str(body.get("session_id") or "")
    user_id = str(body.get("user_id") or "")
    end_all = body.get("all") is True
    if end_all:
        ended = await revoke_all_dashboard_sessions()
        ACTIVE_DASHBOARD_SESSIONS.clear()
    elif sid:
        ended = 1 if await revoke_dashboard_session(sid) else 0
        ACTIVE_DASHBOARD_SESSIONS.pop(sid, None)
    elif user_id.isdigit():
        ended = await revoke_dashboard_sessions_for_user(user_id)
        for key in [k for k, v in ACTIVE_DASHBOARD_SESSIONS.items() if str(v.get("uid")) == user_id]:
            ACTIVE_DASHBOARD_SESSIONS.pop(key, None)
    else:
        raise ApiError(400, "invalid_payload", "Send session_id or user_id.")
    logger.info("Dashboard sessions ended by user %s: %s (target %s).", _user_id(request), ended, "all" if end_all else (sid or user_id))
    return _json({"revoked": ended > 0, "ended": ended, "all": end_all})


# ---------------------------------------------------------------------------
# Global Logs (Bot Owner only; normal Logs and Audit Logs remain separate).
# ---------------------------------------------------------------------------


def _require_bot_owner(request):
    if _user_id(request) != BOT_OWNER_ID:
        raise ApiError(403, "forbidden", "Global Logs are available to the Bot Owner only.")


async def api_creator_global_logs(request):
    _require_bot_owner(request)
    limit = _int_query(request, "limit", 50, 1, 100)
    offset = _int_query(request, "offset", 0, 0, 1_000_000)
    action = _text_query(request, "action")
    rows = await get_global_logs(limit=limit, offset=offset, action=action)
    total = await get_global_logs_count(action=action)
    bot = request.app["bot"]
    items = []
    for row in rows:
        guild = bot.get_guild(int(row["guild_id"]))
        items.append({
            "id": row["id"],
            "guild_id": str(row["guild_id"]),
            "guild_name": guild.name if guild is not None else f"Unavailable server ({row['guild_id']})",
            "action": row["action"],
            "user_id": _sid(row["user_id"]),
            "user_name": _member_name(guild, row["user_id"]) if guild is not None else None,
            "qotd_number": row["qotd_number"],
            "details": _clip(row["details"], 600),
            "created_at": str(row["created_at"]),
        })
    return _json({"total": total, "items": items})


async def api_creator_global_audit(request):
    _require_bot_owner(request)
    await flush_audit_queue()
    limit = _int_query(request, "limit", 50, 1, 100)
    offset = _int_query(request, "offset", 0, 0, 1_000_000)
    status = _text_query(request, "status")
    rows = await get_global_audit_logs(limit=limit, offset=offset, status=status)
    total = await get_global_audit_logs_count(status=status)
    bot = request.app["bot"]
    items = []
    for row in rows:
        guild = bot.get_guild(int(row["guild_id"]))
        items.append({
            "id": row["id"],
            "guild_id": str(row["guild_id"]),
            "guild_name": guild.name if guild is not None else f"Unavailable server ({row['guild_id']})",
            "type": row["interaction_type"],
            "name": row["name"],
            "status": row["status"],
            "user_id": _sid(row["user_id"]),
            "user_name": _member_name(guild, row["user_id"]) if guild is not None else None,
            "channel_id": _sid(row["channel_id"]),
            "details": _clip(row["details"], 600),
            "created_at": str(row["created_at"]),
        })
    return _json({"total": total, "items": items})


# ---------------------------------------------------------------------------
# Global announcements (Admin Panel roles: Bot Owner, Team Owner, Admin, Developer)
# ---------------------------------------------------------------------------


def _validate_announcement_payload(body):
    if not isinstance(body, dict):
        raise ApiError(400, "invalid_payload", "Announcement must be a JSON object.")
    allowed = {"title", "description", "color", "url", "image", "thumbnail", "author", "footer", "fields"}
    unknown = set(body) - allowed
    if unknown:
        raise ApiError(400, "unknown_field", f"Unknown announcement fields: {', '.join(sorted(unknown))}")

    def optional_text(key, limit):
        value = body.get(key)
        if value is None or value == "":
            return None
        if not isinstance(value, str) or len(value) > limit:
            raise ApiError(400, "invalid_announcement", f"{key} must be text with at most {limit} characters.")
        return value.strip() or None

    title = optional_text("title", 256)
    description = optional_text("description", 4096)
    if not title and not description:
        raise ApiError(400, "announcement_content_required", "Add a title or description.")

    result = {
        "title": title,
        "description": description,
        "color": optional_text("color", 7),
        "url": optional_text("url", 500),
        "image": optional_text("image", 500),
        "thumbnail": optional_text("thumbnail", 500),
        "author": optional_text("author", 256),
        "footer": optional_text("footer", 2048),
        "fields": [],
    }
    import re
    for key in ("url", "image", "thumbnail"):
        value = result[key]
        if value and (not re.match(r"^https://", value, re.I) or not urlsplit(value).netloc):
            raise ApiError(400, "invalid_announcement_url", f"{key} must be a valid HTTPS URL.")
    if result["color"]:
        if not re.match(r"^#[0-9a-fA-F]{6}$", result["color"]):
            raise ApiError(400, "invalid_announcement_color", "color must be a six-digit hex color such as #8b5cf6.")
        result["color"] = int(result["color"][1:], 16)
    if "fields" in body and body["fields"] is not None:
        if not isinstance(body["fields"], list) or len(body["fields"]) > 25:
            raise ApiError(400, "invalid_announcement_fields", "fields must be a list with at most 25 entries.")
        for item in body["fields"]:
            if not isinstance(item, dict) or set(item) - {"name", "value", "inline"}:
                raise ApiError(400, "invalid_announcement_fields", "Each field needs name, value and optional inline.")
            name, value = item.get("name"), item.get("value")
            if not isinstance(name, str) or not name.strip() or len(name) > 256:
                raise ApiError(400, "invalid_announcement_fields", "Field names must contain 1–256 characters.")
            if not isinstance(value, str) or not value.strip() or len(value) > 1024:
                raise ApiError(400, "invalid_announcement_fields", "Field values must contain 1–1024 characters.")
            inline = item.get("inline", False)
            if not isinstance(inline, bool):
                raise ApiError(400, "invalid_announcement_fields", "inline must be true or false.")
            result["fields"].append({"name": name.strip(), "value": value.strip(), "inline": inline})
    total = sum(len(str(result[k] or "")) for k in ("title", "description", "author", "footer"))
    total += sum(len(x["name"]) + len(x["value"]) for x in result["fields"])
    if total > 6000:
        raise ApiError(400, "announcement_too_long", "The combined embed text cannot exceed 6000 characters.")
    return result


def _announcement_embed(payload):
    color = payload.get("color")
    embed = disnake.Embed(
        title=payload.get("title"),
        description=payload.get("description"),
        url=payload.get("url"),
        color=disnake.Color(int(color)) if color is not None else None,
    )
    if payload.get("author"):
        embed.set_author(name=payload["author"])
    if payload.get("footer"):
        embed.set_footer(text=payload["footer"])
    if payload.get("image"):
        embed.set_image(url=payload["image"])
    if payload.get("thumbnail"):
        embed.set_thumbnail(url=payload["thumbnail"])
    for item in payload.get("fields", []):
        embed.add_field(name=item["name"], value=item["value"], inline=item.get("inline", False))
    return embed


async def _publish_announcement_to_guild(bot, announcement_id, guild, payload):
    settings = await get_settings(guild.id)
    channel_id = settings["announcement_channel_id"] if settings else None
    if not channel_id:
        return "skipped"
    channel = guild.get_channel(int(channel_id))
    if channel is None:
        try:
            channel = await bot.fetch_channel(int(channel_id))
        except Exception as error:
            await upsert_announcement_delivery(announcement_id, guild.id, int(channel_id), status="failed", error=type(error).__name__)
            return "failed"
    try:
        perms = channel.permissions_for(guild.me)
        if not (perms.view_channel and perms.send_messages and perms.embed_links):
            raise PermissionError("Missing View Channel, Send Messages or Embed Links")
        message = await channel.send(embed=_announcement_embed(payload), allowed_mentions=disnake.AllowedMentions.none())
        await upsert_announcement_delivery(announcement_id, guild.id, channel.id, message.id, "sent", None)
        return "sent"
    except Exception as error:
        await upsert_announcement_delivery(announcement_id, guild.id, int(channel_id), status="failed", error=type(error).__name__)
        return "failed"


async def api_creator_announcements(request):
    _require_console_access(request)
    bot = request.app["bot"]
    items = await list_announcements()
    for item in items:
        for delivery in item.get("deliveries", []):
            guild = bot.get_guild(int(delivery["guild_id"]))
            delivery["guild_name"] = guild.name if guild is not None else None
    return _json({"announcements": items})


async def api_creator_announcement_create(request):
    _require_console_access(request)
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    payload = _validate_announcement_payload(body)
    uid = _user_id(request)
    if rate_limited(str(uid)):
        raise ApiError(429, "rate_limited", "Too many announcement changes. Try again in a minute.")
    bot = request.app["bot"]
    announcement_id = await create_announcement(payload, uid)
    counts = {"sent": 0, "failed": 0, "skipped": 0}
    for guild in list(bot.guilds):
        try:
            result = await _publish_announcement_to_guild(bot, announcement_id, guild, payload)
        except Exception:
            logger.exception("Global announcement delivery failed for guild %s", guild.id)
            result = "failed"
        counts[result] += 1
    return _json({"id": announcement_id, "counts": counts}, status=201)


async def api_creator_announcement_edit(request):
    _require_console_access(request)
    try:
        announcement_id = int(request.match_info["announcement_id"])
    except ValueError:
        raise ApiError(400, "invalid_id", "Invalid announcement ID.") from None
    existing = await get_announcement(announcement_id)
    if existing is None:
        raise ApiError(404, "not_found", "Announcement not found.")
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    payload = _validate_announcement_payload(body)
    if rate_limited(str(_user_id(request))):
        raise ApiError(429, "rate_limited", "Too many announcement changes. Try again in a minute.")
    await update_announcement(announcement_id, payload)
    bot = request.app["bot"]
    updated = failed = 0
    for delivery in existing.get("deliveries", []):
        if delivery["status"] == "missing" or not delivery["message_id"]:
            continue
        try:
            channel = bot.get_channel(int(delivery["channel_id"]))
            if channel is None:
                channel = await bot.fetch_channel(int(delivery["channel_id"]))
            message = await channel.fetch_message(int(delivery["message_id"]))
            await message.edit(embed=_announcement_embed(payload), allowed_mentions=disnake.AllowedMentions.none())
            await upsert_announcement_delivery(announcement_id, delivery["guild_id"], delivery["channel_id"], delivery["message_id"], "sent", None)
            updated += 1
        except disnake.NotFound:
            try:
                await upsert_announcement_delivery(announcement_id, delivery["guild_id"], delivery["channel_id"], delivery["message_id"], "missing", "Message not found")
            except Exception:
                logger.exception("Could not save missing announcement delivery state")
            failed += 1
        except Exception as error:
            try:
                await upsert_announcement_delivery(announcement_id, delivery["guild_id"], delivery["channel_id"], delivery["message_id"], "failed", type(error).__name__)
            except Exception:
                logger.exception("Could not save failed announcement delivery state")
            logger.exception("Could not edit announcement copy for guild %s", delivery["guild_id"])
            failed += 1
    return _json({"updated": updated, "failed": failed})


async def api_creator_announcement_delete(request):
    _require_console_access(request)
    try:
        announcement_id = int(request.match_info["announcement_id"])
    except ValueError:
        raise ApiError(400, "invalid_id", "Invalid announcement ID.") from None
    existing = await get_announcement(announcement_id)
    if existing is None:
        raise ApiError(404, "not_found", "Announcement not found.")
    if rate_limited(str(_user_id(request))):
        raise ApiError(429, "rate_limited", "Too many announcement changes. Try again in a minute.")
    bot = request.app["bot"]
    deleted = failed = 0
    for delivery in existing.get("deliveries", []):
        if not delivery["message_id"]:
            continue
        try:
            channel = bot.get_channel(int(delivery["channel_id"]))
            if channel is None:
                channel = await bot.fetch_channel(int(delivery["channel_id"]))
            message = await channel.fetch_message(int(delivery["message_id"]))
            await message.delete()
            deleted += 1
        except disnake.NotFound:
            deleted += 1  # already deleted; desired state is achieved
        except Exception as error:
            try:
                await upsert_announcement_delivery(announcement_id, delivery["guild_id"], delivery["channel_id"], delivery["message_id"], "failed", type(error).__name__)
            except Exception:
                logger.exception("Could not save failed announcement deletion state")
            logger.exception("Could not delete announcement copy for guild %s", delivery["guild_id"])
            failed += 1
    if failed == 0:
        await delete_announcement(announcement_id)
    return _json({"deleted": deleted, "failed": failed, "removed": failed == 0})



# ---------------------------------------------------------------------------
# Quello Feedback Center
# ---------------------------------------------------------------------------
FEEDBACK_CATEGORIES = {"idea", "bug", "question", "other"}
FEEDBACK_STATUSES = {"new", "reviewing", "planned", "in_progress", "completed", "declined"}

async def _ensure_feedback_storage():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS feedback_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            user_name TEXT NOT NULL, category TEXT NOT NULL, title TEXT NOT NULL,
            body TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_feedback_user ON feedback_items(user_id, created_at DESC)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_feedback_status ON feedback_items(status, updated_at DESC)")
        await db.execute("""CREATE TABLE IF NOT EXISTS feedback_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT, feedback_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL, user_name TEXT NOT NULL, is_staff INTEGER NOT NULL DEFAULT 0,
            body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(feedback_id) REFERENCES feedback_items(id) ON DELETE CASCADE
        )""")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_feedback_messages_item ON feedback_messages(feedback_id, id)")
        await db.commit()

async def _feedback_item(db, item_id):
    db.row_factory = aiosqlite.Row
    cur = await db.execute("SELECT * FROM feedback_items WHERE id=?", (item_id,))
    item = await cur.fetchone()
    if item is None:
        raise ApiError(404, "feedback_not_found", "Feedback entry not found.")
    cur = await db.execute("SELECT id,user_id,user_name,is_staff,body,created_at FROM feedback_messages WHERE feedback_id=? ORDER BY id", (item_id,))
    result = dict(item)
    result["user_id"] = str(result["user_id"]) if result["user_id"] is not None else None
    result["messages"] = [dict(row) for row in await cur.fetchall()]
    for message in result["messages"]:
        message["user_id"] = str(message["user_id"]) if message["user_id"] is not None else None
    return result

async def api_feedback(request):
    await _ensure_feedback_storage()
    uid = _user_id(request)
    is_staff = uid == BOT_OWNER_ID or has_console_access(request.get("developer_team_role"))
    if request.method == "GET":
        async with aiosqlite.connect(DATABASE) as db:
            db.row_factory = aiosqlite.Row
            # One joined query instead of one messages query per ticket (N+1).
            if is_staff and request.query.get("all") == "1":
                cur = await db.execute("SELECT * FROM feedback_items ORDER BY updated_at DESC LIMIT 100")
            else:
                cur = await db.execute("SELECT * FROM feedback_items WHERE user_id=? ORDER BY updated_at DESC LIMIT 100", (uid,))
            items = [dict(row) for row in await cur.fetchall()]
            for item in items:
                item["user_id"] = str(item["user_id"]) if item["user_id"] is not None else None
                item["messages"] = []
            if items:
                marks = ",".join("?" for _ in items)
                cur = await db.execute(
                    "SELECT id,feedback_id,user_id,user_name,is_staff,body,created_at"
                    " FROM feedback_messages WHERE feedback_id IN (" + marks + ") ORDER BY id",
                    [item["id"] for item in items],
                )
                for row in await cur.fetchall():
                    message = dict(row)
                    message["user_id"] = str(message["user_id"]) if message["user_id"] is not None else None
                    feedback_id = message.pop("feedback_id", None)
                    for item in items:
                        if item["id"] == feedback_id:
                            item["messages"].append(message)
                            break
        return _json({"items": items, "staff": is_staff})
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    if not isinstance(body, dict) or rate_limited(str(uid)):
        raise ApiError(429 if isinstance(body, dict) else 400, "rate_limited" if isinstance(body, dict) else "invalid_payload", "Too many requests or invalid payload.")
    action = body.get("action", "create")
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        if action == "create":
            category = str(body.get("category", "other")).strip().lower()
            title = str(body.get("title", "")).strip()
            message = str(body.get("body", "")).strip()
            if category not in FEEDBACK_CATEGORIES or not 5 <= len(title) <= 100 or not 10 <= len(message) <= 4000:
                raise ApiError(400, "invalid_feedback", "Choose a valid category; title must be 5–100 characters and description 10–4000 characters.")
            cur = await db.execute("INSERT INTO feedback_items(user_id,user_name,category,title,body) VALUES(?,?,?,?,?)", (uid, str(request["user"].get("name") or "Discord user")[:80], category, title, message))
            item_id = cur.lastrowid
            await db.commit()
            return _json({"item": await _feedback_item(db, item_id)}, 201)
        item_id = body.get("id")
        if isinstance(item_id, bool) or not isinstance(item_id, int) or item_id < 1:
            raise ApiError(400, "invalid_feedback_id", "A valid feedback ID is required.")
        item = await _feedback_item(db, item_id)
        if int(item["user_id"]) != uid and not is_staff:
            raise ApiError(404, "feedback_not_found", "Feedback entry not found.")
        if action == "reply":
            message = str(body.get("body", "")).strip()
            if not 1 <= len(message) <= 2000:
                raise ApiError(400, "invalid_reply", "Reply must contain 1–2000 characters.")
            await db.execute("INSERT INTO feedback_messages(feedback_id,user_id,user_name,is_staff,body) VALUES(?,?,?,?,?)", (item_id, uid, str(request["user"].get("name") or "Discord user")[:80], int(is_staff), message))
        elif action == "status":
            if not is_staff:
                raise ApiError(403, "forbidden", "Only the Quello team can update feedback status.")
            status = str(body.get("status", ""))
            if status not in FEEDBACK_STATUSES:
                raise ApiError(400, "invalid_status", "Unknown feedback status.")
            await db.execute("UPDATE feedback_items SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", (status, item_id))
        else:
            raise ApiError(400, "invalid_action", "Supported actions are create, reply and status.")
        await db.execute("UPDATE feedback_items SET updated_at=CURRENT_TIMESTAMP WHERE id=?", (item_id,))
        await db.commit()
        return _json({"item": await _feedback_item(db, item_id)})


# ---------------------------------------------------------------------------
# Opt-in Server Discovery directory
# ---------------------------------------------------------------------------
async def _ensure_discovery_storage():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS server_discovery (
            guild_id INTEGER PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0,
            description TEXT NOT NULL DEFAULT '', category TEXT NOT NULL DEFAULT 'community',
            invite_url TEXT NOT NULL DEFAULT '', updated_by INTEGER NOT NULL,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_discovery_enabled ON server_discovery(enabled, updated_at DESC)")
        await db.commit()

DISCOVERY_CATEGORIES = {"community", "gaming", "technology", "creative", "education", "other"}

def _valid_discord_invite(value):
    value = str(value or '').strip()
    if not value:
        return ''
    from urllib.parse import urlsplit
    parsed = urlsplit(value)
    if parsed.scheme != 'https' or parsed.netloc not in {'discord.gg', 'www.discord.gg', 'discord.com', 'www.discord.com'}:
        raise ApiError(400, 'invalid_invite', 'Use a valid HTTPS Discord invite URL.')
    if parsed.netloc.endswith('discord.com') and not parsed.path.startswith('/invite/'):
        raise ApiError(400, 'invalid_invite', 'Use a valid Discord invite URL.')
    if parsed.netloc.endswith('discord.gg') and not parsed.path.strip('/'):
        raise ApiError(400, 'invalid_invite', 'Use a valid Discord invite URL.')
    return value[:200]

async def api_server_discovery_public(request):
    await _ensure_discovery_storage()
    category = request.query.get('category', '').strip().lower()
    search = request.query.get('q', '').strip().casefold()[:80]
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("""SELECT d.guild_id,d.description,d.category,d.invite_url,d.updated_at
            FROM server_discovery d
            JOIN server_portal_settings p ON p.guild_id=d.guild_id AND p.enabled=1
            WHERE d.enabled=1 ORDER BY d.updated_at DESC LIMIT 200""")
        rows = await cur.fetchall()
    results = []
    bot = request.app['bot']
    for row in rows:
        guild = bot.get_guild(int(row['guild_id']))
        if guild is None:
            continue
        if category and row['category'] != category:
            continue
        if search and search not in guild.name.casefold() and search not in row['description'].casefold():
            continue
        results.append({'guild_id': str(guild.id), 'name': guild.name, 'description': row['description'],
            'category': row['category'], 'icon': str(guild.icon.url) if guild.icon else None,
            'member_count': getattr(guild, 'member_count', None), 'invite_url': row['invite_url'],
            'portal_enabled': True})
    return _json({'servers': results, 'categories': sorted(DISCOVERY_CATEGORIES)})

# ---------------------------------------------------------------------------
# Global Analytics (TZ 9): public ecosystem aggregates, real data only
# ---------------------------------------------------------------------------

ANALYTICS_WINDOW_DAYS = {"24h": 1, "7d": 7, "30d": 30, "90d": 90, "12m": 365, "all": 0}


def _analytics_range(query):
    """Resolve the ?period= (or from/to) filter to an inclusive day window."""
    period = (query.get("period") or "30d").strip().lower()
    if period in ANALYTICS_WINDOW_DAYS:
        days = ANALYTICS_WINDOW_DAYS[period]
        if days == 0:
            return None, None
        return days, None
    if period == "custom":
        try:
            date_from = str(query.get("from") or "")
            date_to = str(query.get("to") or "")
            import datetime as _dt
            f = _dt.date.fromisoformat(date_from)
            t = _dt.date.fromisoformat(date_to)
            if t < f:
                f, t = t, f
            return None, (f, t)
        except (ValueError, TypeError):
            raise ApiError(400, "invalid_range", "from and to must be ISO dates (YYYY-MM-DD).") from None
    raise ApiError(400, "invalid_period", "Unknown period.")


def _days_clause(days, column="created_at"):
    if days is None:
        return f"date({column}, ?)", None
    return None, None


async def _analytics_payload(bot, query):
    days, date_range = _analytics_range(query)

    def cond_for(column, params):
        """SQL condition on `column` for the selected window (TZ 9.4)."""
        if date_range is not None:
            d1, d2 = date_range
            params.extend([d1.isoformat(), d2.isoformat()])
            return f"date({column}) BETWEEN date(?) AND date(?)"
        if not days:  # 0 / None = all time
            return f"{column} IS NOT NULL"
        params.append(f"-{int(days)} days")
        return f"{column} >= datetime('now', ?)"

    await _ensure_profile_storage()
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        async def scalar(sql, params):
            cur = await db.execute(sql, params)
            row = await cur.fetchone()
            return int((list(row)[0] if row else 0) or 0)

        c1 = []; cond_a = cond_for("created_at", c1)
        total_answers = await scalar(f"SELECT COUNT(*) FROM qotd_answers WHERE {cond_a}", c1)
        total_qotds = await scalar(f"SELECT COUNT(*) FROM qotd WHERE {cond_a}", c1)
        active_users = await scalar(f"SELECT COUNT(DISTINCT user_id) FROM qotd_answers WHERE {cond_a}", c1)
        active_servers = await scalar(
            f"SELECT COUNT(DISTINCT guild_id) FROM qotd_answers WHERE {cond_a}", c1)
        total_servers = await scalar("SELECT COUNT(DISTINCT guild_id) FROM qotd", [])
        total_users = await scalar("SELECT COUNT(DISTINCT user_id) FROM qotd_answers", [])
        dau = await scalar("SELECT COUNT(DISTINCT user_id) FROM qotd_answers WHERE created_at >= datetime('now', '-1 day')", [])
        wau = await scalar("SELECT COUNT(DISTINCT user_id) FROM qotd_answers WHERE created_at >= datetime('now', '-7 day')", [])
        mau = await scalar("SELECT COUNT(DISTINCT user_id) FROM qotd_answers WHERE created_at >= datetime('now', '-30 day')", [])
        total_achievements = await scalar("SELECT COUNT(*) FROM user_achievements", [])

        # daily series for the charts (bounded: last 365 days for 'all')
        if date_range is None and not days:
            s_cond = "created_at >= datetime('now', '-365 day')"
            s_params = []
            u_cond = s_cond
        else:
            s_p = []; s_cond = cond_for("created_at", s_p)
            s_params = s_p
            u_p = []; u_cond = cond_for("first_day", u_p) if date_range is not None else s_cond
            s_params = s_p or u_p
        cur = await db.execute(
            f"""SELECT date(created_at) AS d, COUNT(*) AS n FROM qotd_answers
                WHERE {s_cond} GROUP BY date(created_at) ORDER BY d ASC""", s_params)
        answers_series = [{"date": r["d"], "value": int(r["n"])} for r in await cur.fetchall()]
        cur = await db.execute(
            f"""SELECT date(created_at) AS d, COUNT(*) AS n FROM qotd
                WHERE {s_cond} GROUP BY date(created_at) ORDER BY d ASC""", s_params)
        qotds_series = [{"date": r["d"], "value": int(r["n"])} for r in await cur.fetchall()]
        cur = await db.execute(
            f"""SELECT first_day AS d, COUNT(*) AS n FROM (
                    SELECT user_id, MIN(date(created_at)) AS first_day FROM qotd_answers
                    WHERE created_at IS NOT NULL GROUP BY user_id
                ) WHERE {u_cond.replace('created_at', 'first_day')}
                GROUP BY first_day ORDER BY d ASC""", s_params)
        users_series = [{"date": r["d"], "value": int(r["n"])} for r in await cur.fetchall()]
        cur = await db.execute(
            f"""SELECT date(created_at) AS d, COUNT(DISTINCT guild_id) AS n FROM qotd_answers
                WHERE {s_cond} GROUP BY date(created_at) ORDER BY d ASC""", s_params)
        servers_series = [{"date": r["d"], "value": int(r["n"])} for r in await cur.fetchall()]
        cur = await db.execute(
            """SELECT achievement_key, COUNT(*) AS holders FROM user_achievements
               GROUP BY achievement_key ORDER BY holders DESC LIMIT 20""")
        achievements = [{"key": r["achievement_key"], "holders": int(r["holders"])} for r in await cur.fetchall()]

    growth = {"answers": answers_series, "qotds": qotds_series, "users": users_series, "servers": servers_series}
    return {
        "period": query.get("period") or "30d",
        "totals": {"users": total_users, "servers": total_servers, "qotds": total_qotds,
                   "answers": total_answers, "achievements": total_achievements,
                   "active_users": active_users, "active_servers": active_servers,
                   "dau": dau, "wau": wau, "mau": mau},
        "growth": growth,
        "achievements": achievements,
    }


async def api_public_analytics(request):
    """Public read-only ecosystem analytics (TZ 9): aggregates only, no private data."""
    return _json(await _analytics_payload(request.app["bot"], request.query))


# ---------------------------------------------------------------------------
# Server Portal (TZ 6): public per-server page with owner-controlled visibility
# ---------------------------------------------------------------------------
PORTAL_CACHE_TTL = 60
PORTAL_CACHE = {}

PORTAL_TOGGLE_FIELDS = ("show_statistics", "show_leaderboard", "show_archive", "show_achievements", "show_invite", "allow_indexing")


async def _ensure_portal_storage():
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS server_portal_settings (
            guild_id INTEGER PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 0,
            description TEXT NOT NULL DEFAULT '',
            show_statistics INTEGER NOT NULL DEFAULT 1,
            show_leaderboard INTEGER NOT NULL DEFAULT 1,
            show_archive INTEGER NOT NULL DEFAULT 1,
            show_achievements INTEGER NOT NULL DEFAULT 1,
            show_invite INTEGER NOT NULL DEFAULT 1,
            allow_indexing INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        await db.commit()


async def _load_portal_settings(guild_id):
    await _ensure_portal_storage()
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM server_portal_settings WHERE guild_id=?", (int(guild_id),))
        row = await cur.fetchone()
    if row is None:
        return {"enabled": False, "description": "", "show_statistics": True, "show_leaderboard": True,
                "show_archive": True, "show_achievements": True, "show_invite": True, "allow_indexing": False}
    settings = dict(row)
    settings.pop("guild_id", None)
    for key in ("enabled",) + PORTAL_TOGGLE_FIELDS:
        settings[key] = bool(settings[key])
    return settings


async def _save_portal_settings(guild_id, settings):
    await _ensure_portal_storage()
    fields = ("enabled", "description", "show_statistics", "show_leaderboard",
              "show_archive", "show_achievements", "show_invite", "allow_indexing")
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute(
            """INSERT INTO server_portal_settings (guild_id, enabled, description, show_statistics,
                show_leaderboard, show_archive, show_achievements, show_invite, allow_indexing)
            VALUES (?,?,?,?,?,?,?,?,?)
            ON CONFLICT(guild_id) DO UPDATE SET enabled=excluded.enabled, description=excluded.description,
                show_statistics=excluded.show_statistics, show_leaderboard=excluded.show_leaderboard,
                show_archive=excluded.show_archive, show_achievements=excluded.show_achievements,
                show_invite=excluded.show_invite, allow_indexing=excluded.allow_indexing,
                updated_at=CURRENT_TIMESTAMP""",
            (int(guild_id), int(bool(settings["enabled"])), str(settings["description"])[:500],
             int(bool(settings["show_statistics"])), int(bool(settings["show_leaderboard"])),
             int(bool(settings["show_archive"])), int(bool(settings["show_achievements"])),
             int(bool(settings["show_invite"])), int(bool(settings["allow_indexing"]))),
        )
        await db.commit()
        # TZ 7.3: the public directory only lists servers with an enabled portal.
        # Turning the portal off silently disables the discovery listing too.
        if not settings["enabled"]:
            await db.execute("UPDATE server_discovery SET enabled=0 WHERE guild_id=?", (int(guild_id),))
            await db.commit()
    PORTAL_CACHE.pop(int(guild_id), None)


async def _portal_payload(guild_id, bot, query=None):
    """Public portal data; raises 404 unless the owner enabled the portal.

    ``query`` filters the public question archive by a question-text substring;
    searched payloads bypass the cache (they are per-search, not canonical).
    """
    search_term = None
    if query:
        term = str(query).strip()
        if term:
            search_term = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    cached = PORTAL_CACHE.get(int(guild_id))
    now = time.monotonic()
    if search_term is None and cached is not None and now - cached[0] < PORTAL_CACHE_TTL:
        return cached[1]
    settings = await _load_portal_settings(guild_id)
    if not settings["enabled"]:
        raise ApiError(404, "portal_disabled", "This server portal is not available.")
    guild = bot.get_guild(int(guild_id)) if bot else None
    if guild is None:
        raise ApiError(404, "portal_gone", "The server is no longer connected to Quello.")
    payload = {
        "guild_id": str(int(guild_id)),
        "name": guild.name,
        "icon": str(guild.icon.url) if guild.icon else None,
        "banner": str(guild.banner.url) if getattr(guild, "banner", None) else None,
        "description": settings["description"],
        "member_count": getattr(guild, "member_count", None),
        "connected": True,
        "search_query": term if search_term is not None else None,
    }
    async with aiosqlite.connect(DATABASE) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """SELECT (SELECT COUNT(*) FROM qotd WHERE guild_id=?) AS qotds,
                      (SELECT COUNT(*) FROM qotd_answers WHERE guild_id=?) AS answers,
                      (SELECT COUNT(DISTINCT user_id) FROM qotd_answers WHERE guild_id=?) AS unique_answerers""",
            (int(guild_id), int(guild_id), int(guild_id)))
        row = await cur.fetchone()
        total_qotds = int(row["qotds"] or 0)
        total_answers = int(row["answers"] or 0)
        unique_answerers = int(row["unique_answerers"] or 0)
        cur = await db.execute("SELECT COUNT(DISTINCT user_id) FROM qotd_answers WHERE guild_id=?", (int(guild_id),))
        quelle_users = int((await cur.fetchone())[0] or 0)
    stats = {"qotds": total_qotds, "answers": total_answers,
             "avg_answers_per_qotd": round(total_answers / total_qotds, 2) if total_qotds else 0,
             "unique_answerers": unique_answerers, "quelle_users": quelle_users}
    if settings["show_statistics"]:
        payload["statistics"] = stats
        async with aiosqlite.connect(DATABASE) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """SELECT date(created_at) AS d, COUNT(*) AS n FROM qotd_answers
                   WHERE guild_id=? AND created_at >= datetime('now', '-30 day')
                   GROUP BY date(created_at) ORDER BY d ASC""", (int(guild_id),))
            payload["activity"] = {"daily": [{"date": r["d"], "answers": int(r["n"])} for r in await cur.fetchall()]}
    if settings["show_leaderboard"]:
        async with aiosqlite.connect(DATABASE) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """SELECT answers.user_id, COUNT(*) AS answers
                   FROM qotd_answers AS answers
                   WHERE answers.guild_id=?
                     AND answers.user_id NOT IN (SELECT user_id FROM user_profile_settings WHERE leaderboard_opt_out=1)
                   GROUP BY answers.user_id ORDER BY answers DESC, answers.user_id ASC LIMIT 10""",
                (int(guild_id),))
            payload["leaderboard"] = [{"user_id": str(r["user_id"]), "answers": int(r["answers"])} for r in await cur.fetchall()]
    if settings["show_archive"]:
        archive_conditions = "q.guild_id=?"
        archive_params = [int(guild_id)]
        if search_term is not None:
            archive_conditions += " AND q.question LIKE ? ESCAPE '\\'"
            archive_params.append(search_term)
        async with aiosqlite.connect(DATABASE) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """SELECT q.question, q.created_at, q.posted_at, q.qotd_number,
                          (SELECT name FROM qotd_categories c WHERE c.id=q.category_id AND c.guild_id=q.guild_id) AS category,
                          (SELECT COUNT(*) FROM qotd_answers a WHERE a.guild_id=q.guild_id AND a.qotd_id=q.id) AS answer_count
                   FROM qotd q WHERE {conditions} ORDER BY q.created_at DESC LIMIT 20""".format(conditions=archive_conditions),
                archive_params)
            payload["questions"] = [{"question": r["question"], "number": r["qotd_number"],
                                     "category": r["category"],
                                     "date": r["posted_at"] or r["created_at"],
                                     "answer_count": int(r["answer_count"] or 0)} for r in await cur.fetchall()]
    if settings["show_achievements"]:
        await _ensure_profile_storage()
        async with aiosqlite.connect(DATABASE) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """SELECT achievement_key, COUNT(*) AS holders FROM user_achievements
                   WHERE guild_id=0 AND user_id IN (SELECT DISTINCT user_id FROM qotd_answers WHERE guild_id=?)
                   GROUP BY achievement_key ORDER BY holders DESC LIMIT 12""", (int(guild_id),))
            payload["achievements"] = [{"key": r["achievement_key"], "holders": int(r["holders"])} for r in await cur.fetchall()]
    discord_invite = None
    if settings["show_invite"]:
        await _ensure_discovery_storage()
        async with aiosqlite.connect(DATABASE) as db:
            cur = await db.execute("SELECT invite_url FROM server_discovery WHERE guild_id=?", (int(guild_id),))
            row = await cur.fetchone()
        if row and row["invite_url"]:
            discord_invite = row["invite_url"]
    payload["invite_url"] = discord_invite
    payload["allow_indexing"] = settings["allow_indexing"]
    if search_term is None:
        PORTAL_CACHE[int(guild_id)] = (now, payload)
    return payload


async def api_server_portal(request):
    """Public read-only Server Portal page data (TZ 6.2): 404 unless enabled."""
    raw = request.match_info["guild_id"]
    if not re.fullmatch(r"[0-9]{5,22}", raw):
        raise ApiError(400, "invalid_guild", "Invalid server id.")
    query = request.query.get("q") or None
    if query and len(query) > 100:
        query = query[:100]
    return _json(await _portal_payload(raw, request.app["bot"], query=query))


async def api_portal_settings(request):
    """GET/PATCH the Server Portal settings (owner or Discord administrator)."""
    await _ensure_portal_storage()
    bot = request.app["bot"]
    uid = _user_id(request)
    raw = request.match_info["guild_id"]
    try:
        guild_id = int(raw)
    except (TypeError, ValueError):
        raise ApiError(400, "invalid_guild", "A valid server ID is required.") from None
    guild = bot.get_guild(guild_id)
    if guild is None or await get_access(uid, guild, manageable_guilds=request["user"].get("manageable_guilds", [])) != "owner":
        raise ApiError(403, "forbidden", "Only the server owner or a Discord administrator can manage the portal.")
    if request.method == "GET":
        return _json({"settings": await _load_portal_settings(guild_id)})
    if rate_limited(str(uid)):
        raise ApiError(429, "rate_limited", "Too many changes. Try again in a minute.")
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, "invalid_json", "The body must be JSON.") from None
    if not isinstance(body, dict):
        raise ApiError(400, "invalid_payload", "A JSON object is required.")
    settings = await _load_portal_settings(guild_id)
    if "enabled" in body:
        settings["enabled"] = body["enabled"] is True
    if "description" in body:
        settings["description"] = str(body["description"]).strip()[:500]
    for key in PORTAL_TOGGLE_FIELDS:
        if key in body:
            settings[key] = body[key] is True
    if settings["enabled"] and not settings["description"].strip():
        settings["description"] = f"{guild.name} on Quello."
    await _save_portal_settings(guild_id, settings)
    settings["portal_url"] = f"{DASHBOARD_SITE_URL}/server-portal.html?g={guild_id}"
    return _json({"settings": settings})


async def api_server_discovery_manage(request):
    await _ensure_discovery_storage()
    bot = request.app['bot']
    uid = _user_id(request)
    if request.method == 'GET':
        items = []
        for guild in bot.guilds:
            level = await get_access(uid, guild, manageable_guilds=request['user'].get('manageable_guilds', []))
            if level != 'owner':
                continue
            async with aiosqlite.connect(DATABASE) as db:
                db.row_factory = aiosqlite.Row
                cur = await db.execute('SELECT * FROM server_discovery WHERE guild_id=?', (guild.id,))
                row = await cur.fetchone()
            items.append({'guild_id': str(guild.id), 'name': guild.name, 'enabled': bool(row['enabled']) if row else False,
                'description': row['description'] if row else '', 'category': row['category'] if row else 'community',
                'invite_url': row['invite_url'] if row else '', 'portal': await _load_portal_settings(guild.id)})
        return _json({'servers': items, 'categories': sorted(DISCOVERY_CATEGORIES)})
    if rate_limited(str(uid)):
        raise ApiError(429, 'rate_limited', 'Too many changes. Try again in a minute.')
    try:
        body = await request.json()
    except (ValueError, UnicodeDecodeError):
        raise ApiError(400, 'invalid_json', 'The body must be JSON.') from None
    if not isinstance(body, dict):
        raise ApiError(400, 'invalid_payload', 'A JSON object is required.')
    try:
        guild_id = int(body.get('guild_id'))
    except (TypeError, ValueError):
        raise ApiError(400, 'invalid_guild', 'A valid server ID is required.') from None
    guild = bot.get_guild(guild_id)
    if guild is None or await get_access(uid, guild, manageable_guilds=request['user'].get('manageable_guilds', [])) != 'owner':
        raise ApiError(403, 'forbidden', 'Only the server owner or a Discord administrator can manage its listing.')
    enabled = body.get('enabled') is True
    description = str(body.get('description', '')).strip()
    category = str(body.get('category', 'community')).strip().lower()
    invite_url = _valid_discord_invite(body.get('invite_url'))
    if len(description) > 500 or category not in DISCOVERY_CATEGORIES:
        raise ApiError(400, 'invalid_listing', 'Description must be at most 500 characters and category must be valid.')
    if enabled and not invite_url:
        raise ApiError(400, 'invite_required', 'Add a Discord invite before publishing the listing.')
    if enabled:
        portal = await _load_portal_settings(guild_id)
        if not portal["enabled"]:
            raise ApiError(400, 'portal_required', 'Enable the Server Portal before publishing the listing.')
    async with aiosqlite.connect(DATABASE) as db:
        await db.execute("""INSERT INTO server_discovery(guild_id,enabled,description,category,invite_url,updated_by,updated_at)
            VALUES(?,?,?,?,?,?,CURRENT_TIMESTAMP) ON CONFLICT(guild_id) DO UPDATE SET enabled=excluded.enabled,
            description=excluded.description,category=excluded.category,invite_url=excluded.invite_url,
            updated_by=excluded.updated_by,updated_at=CURRENT_TIMESTAMP""",
            (guild_id, int(enabled), description, category, invite_url, uid))
        await db.commit()
    return _json({'saved': True, 'enabled': enabled, 'guild_id': str(guild_id)})

def create_app(bot) -> "web.Application":
    app = web.Application(middlewares=[middleware])
    app["bot"] = bot
    app.router.add_get("/health", health)
    app.router.add_get("/public/global-leaderboard", api_public_global_leaderboard)
    app.router.add_get("/public/creator", api_public_creator)
    app.router.add_get("/public/server-discovery", api_server_discovery_public)
    app.router.add_get("/public/server-portal/{guild_id}", api_server_portal)
    app.router.add_get("/public/analytics", api_public_analytics)
    app.router.add_route("GET", "/api/guilds/{guild_id}/portal", api_portal_settings)
    app.router.add_route("PATCH", "/api/guilds/{guild_id}/portal", api_portal_settings)
    app.router.add_route("GET", "/api/server-discovery", api_server_discovery_manage)
    app.router.add_post("/api/server-discovery", api_server_discovery_manage)
    app.router.add_get("/api/profile", api_profile)
    app.router.add_route("GET", "/api/feedback", api_feedback)
    app.router.add_route("POST", "/api/feedback", api_feedback)
    app.router.add_get("/auth/login", auth_login)
    app.router.add_get("/auth/callback", auth_callback)
    app.router.add_get("/api/me", api_me)
    app.router.add_get("/api/creator/overview", api_creator_overview)
    app.router.add_get("/api/creator/diagnostics", api_creator_diagnostics)
    app.router.add_get("/api/creator/developer/overview", api_creator_developer_overview)
    app.router.add_get("/api/creator/team", api_creator_team)
    app.router.add_get("/api/creator/technical-work", api_creator_technical_work)
    app.router.add_patch("/api/creator/technical-work", api_creator_technical_work)
    app.router.add_get("/api/creator/sessions", api_creator_sessions)
    app.router.add_delete("/api/creator/sessions", api_creator_sessions)
    app.router.add_delete("/api/me/sessions", api_me_sessions)
    app.router.add_get("/api/creator/announcements", api_creator_announcements)
    app.router.add_get("/api/creator/global-logs", api_creator_global_logs)
    app.router.add_get("/api/creator/global-audit", api_creator_global_audit)
    app.router.add_post("/api/creator/announcements", api_creator_announcement_create)
    app.router.add_patch("/api/creator/announcements/{announcement_id}", api_creator_announcement_edit)
    app.router.add_delete("/api/creator/announcements/{announcement_id}", api_creator_announcement_delete)
    app.router.add_get("/api/guilds", api_guilds)
    app.router.add_get("/api/guilds/{guild_id}", api_guild)
    app.router.add_patch("/api/guilds/{guild_id}/config", api_patch_config)
    app.router.add_patch("/api/guilds/{guild_id}/state", api_patch_state)
    app.router.add_get("/api/guilds/{guild_id}/qotds", api_qotds)
    app.router.add_post("/api/guilds/{guild_id}/qotds", api_qotd_create)
    app.router.add_post("/api/guilds/{guild_id}/qotds/random", api_qotd_random)
    app.router.add_patch("/api/guilds/{guild_id}/qotds/{qotd_id}", api_qotd_edit)
    app.router.add_delete("/api/guilds/{guild_id}/qotds/{qotd_id}", api_qotd_delete)
    app.router.add_get("/api/guilds/{guild_id}/suggestions", api_suggestions)
    app.router.add_post("/api/guilds/{guild_id}/suggestions/{suggestion_id}/approve", api_suggestion_approve)
    app.router.add_post("/api/guilds/{guild_id}/suggestions/{suggestion_id}/reject", api_suggestion_reject)
    app.router.add_get("/api/guilds/{guild_id}/logs", api_logs)
    app.router.add_get("/api/guilds/{guild_id}/audit", api_audit)
    app.router.add_post("/api/guilds/{guild_id}/counter/reset", api_counter_reset)
    app.router.add_post("/api/guilds/{guild_id}/logs/reset", api_logs_reset)
    app.router.add_post("/api/guilds/{guild_id}/wipe", api_guild_wipe)
    app.router.add_post("/api/creator/wipe-all-data", api_creator_wipe_all)
    app.router.add_get("/api/creator/wipe-batches", api_creator_wipe_batches)
    app.router.add_post("/api/creator/undo-wipe", api_creator_undo_wipe)
    app.router.add_get("/api/guilds/{guild_id}/schedule", api_schedule_get)
    app.router.add_patch("/api/guilds/{guild_id}/schedule", api_schedule_patch)
    app.router.add_get("/api/guilds/{guild_id}/leaderboard", api_leaderboard)
    app.router.add_get("/api/guilds/{guild_id}/statistics", api_statistics)
    app.router.add_get("/public/achievements/catalog", api_achievements_catalog)
    app.router.add_get("/assets/achievements/{filename}", api_achievement_banner)
    app.router.add_get("/api/profile/achievements", api_profile_achievements)
    app.router.add_route("GET", "/api/profile/privacy", api_profile_privacy)
    app.router.add_route("PATCH", "/api/profile/privacy", api_profile_privacy)
    app.router.add_get("/api/profile/answers", api_profile_answers)
    app.router.add_get("/api/profile/activity", api_profile_activity)
    app.router.add_get("/public/profile/{user_id}", api_public_profile)
    app.router.add_get("/api/creator/servers", api_creator_servers)
    app.router.add_post("/api/creator/force-leave", api_creator_force_leave)
    return app


async def start_dashboard(bot):
    """Start the API once (on_ready can fire again after a gateway reconnect)."""
    if not DASHBOARD_ENABLED or getattr(bot, "_dashboard_runner", None) is not None:
        return
    await load_technical_work_state(force=True)
    runner = web.AppRunner(create_app(bot))
    await runner.setup()
    site = web.TCPSite(runner, DASHBOARD_HOST, DASHBOARD_PORT)
    await site.start()
    bot._dashboard_runner = runner
    logger.info("Dashboard API listening on %s:%s", DASHBOARD_HOST, DASHBOARD_PORT)
