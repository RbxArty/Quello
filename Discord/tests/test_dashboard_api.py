# Copyright (c) 2026 Quello. All rights reserved.
"""Pure-logic checks for the website API: tokens, permissions and validation."""
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import disnake
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import dashboard_api as api  # noqa: E402

SECRET = "unit-test-secret"
GUILD_ID = 1000


def _guild(owner_id=1, roles=(2001, 2002), channels=(3001, 3002)):
    guild = MagicMock()
    guild.id = GUILD_ID
    guild.owner_id = owner_id
    role_objects = {rid: SimpleNamespace(id=rid) for rid in (*roles, GUILD_ID)}
    guild.get_role.side_effect = role_objects.get

    channel_objects = {}
    for cid in channels:
        channel = MagicMock(spec=disnake.TextChannel)
        channel.id = cid
        channel.name = f"channel-{cid}"
        channel_objects[cid] = channel
    voice = MagicMock(spec=disnake.VoiceChannel)
    voice.id = 3999
    channel_objects[3999] = voice
    guild.get_channel.side_effect = channel_objects.get
    return guild


def _row(**overrides):
    row = {
        "role_id": None,
        "allowed_role_id": 2001,
        "english_channel_id": 3001,
        "russian_channel_id": None,
        "qotd_channel_id": 3001,
        "announcement_channel_id": None,
        "bot_language": "en",
        "mention_everyone": 0,
        "mention_here": 0,
        "maintenance_enabled": 0,
        "lock_enabled": 0,
        "inactivity_leave_months": 3,
        "weekly_summary": 0,
        "weekly_summary_channel_id": None,
    }
    row.update(overrides)
    return row


# --- tokens -----------------------------------------------------------------

def test_session_roundtrip():
    token = api.make_session({"id": 42, "username": "arty", "avatar": None}, SECRET, 7, now=1000)
    payload = api.verify_token(token, "session", SECRET, now=1001)
    assert payload["uid"] == "42"
    assert payload["name"] == "arty"


def test_tampered_token_is_rejected():
    token = api.make_session({"id": 42, "username": "a"}, SECRET, 7, now=1000)
    body, signature = token.split(".")
    forged = api._b64(b'{"t":"session","uid":"1","name":"x","exp":99999999999}') + "." + signature
    assert api.verify_token(forged, "session", SECRET, now=1001) is None
    assert api.verify_token(token, "session", "another-secret", now=1001) is None
    assert api.verify_token(body, "session", SECRET, now=1001) is None


def test_expired_token_is_rejected():
    token = api.make_session({"id": 42, "username": "a"}, SECRET, 1, now=1000)
    assert api.verify_token(token, "session", SECRET, now=1000 + 86400 + 1) is None


def test_token_is_invalid_at_the_exact_expiry_instant():
    token = api.make_session({"id": 42, "username": "a"}, SECRET, 1, now=1000)
    assert api.verify_token(token, "session", SECRET, now=1000 + 86400) is None


@pytest.mark.parametrize("expiry", [None, "9999999999", True, float("nan"), float("inf")])
def test_malformed_expiry_is_rejected(expiry):
    token = api.sign_token({"t": "session", "uid": "42", "exp": expiry}, SECRET)
    assert api.verify_token(token, "session", SECRET, now=1000) is None


@pytest.mark.parametrize("now", ["1000", "qotd.db", True, object(), float("nan")])
def test_non_numeric_now_rejects_the_token(now):
    """`now` is a clock, not token data: a wrong type must never accept a token."""
    token = api.make_session({"id": 42, "username": "a"}, SECRET, 7, now=1000)
    assert api.verify_token(token, "session", SECRET, now=1001) is not None  # control
    assert api.verify_token(token, "session", SECRET, now) is None


def test_state_cannot_be_used_as_session():
    state = api.make_state(SECRET, now=1000)
    assert api.verify_token(state, "state", SECRET, now=1001) is not None
    assert api.verify_token(state, "session", SECRET, now=1001) is None
    assert api.verify_token(state, "state", SECRET, now=1000 + api.STATE_TTL + 1) is None


def test_oauth_state_must_match_the_browser_cookie(monkeypatch):
    monkeypatch.setattr(api, "DASHBOARD_SESSION_SECRET", SECRET)
    state = api.make_state(SECRET)
    assert api._oauth_state_is_valid(state, state)
    assert not api._oauth_state_is_valid(state, None)
    assert not api._oauth_state_is_valid(state, "different-browser-state")
    assert not api._oauth_state_is_valid("forged", state)


@pytest.mark.parametrize("junk", [None, "", "abc", "a.b.c", 5, "."])
def test_garbage_tokens_are_rejected(junk):
    assert api.verify_token(junk, "session", SECRET) is None


# --- permissions ------------------------------------------------------------

def test_only_owner_or_bot_owner_can_manage():
    guild = _guild(owner_id=7)
    assert api.can_manage_guild(7, guild)
    assert api.can_manage_guild(api.BOT_OWNER_ID, guild)
    assert not api.can_manage_guild(8, guild)


# --- ids --------------------------------------------------------------------

@pytest.mark.parametrize("value,expected", [("123", 123), (123, 123)])
def test_parse_id_accepts_snowflakes(value, expected):
    assert api.parse_id(value) == expected


@pytest.mark.parametrize("value", [True, "", "-1", "1.5", "abc", 0, -4, None, "9" * 30])
def test_parse_id_rejects_everything_else(value):
    with pytest.raises(ValueError):
        api.parse_id(value)


def test_ids_are_serialised_as_strings():
    config = api.serialize_config(_row(allowed_role_id=1234567890123456789))
    assert config["allowed_role"] == "1234567890123456789"
    assert config["mention_role"] is None
    assert config["announcement_channel"] is None


# --- validation -------------------------------------------------------------

def test_valid_changes_return_only_changed_columns():
    guild = _guild()
    fields = api.validate_changes(
        guild,
        {"mention_role": "2002", "qotd_channel": "3001", "bot_language": "ru", "mention_here": True},
        _row(),
    )
    # qotd_channel already was 3001, so it is not written again.
    assert fields == {"role_id": 2002, "bot_language": "ru", "mention_here": 1}


def test_nothing_changed_gives_no_fields():
    assert api.validate_changes(_guild(), {"bot_language": "en"}, _row()) == {}


@pytest.mark.parametrize("body", [
    {},
    [],
    {"nonsense": 1},
    {"allowed_role": None},                      # the manager role can never be cleared
    {"allowed_role": "9999"},                    # not a role of this server
    {"mention_role": str(GUILD_ID)},             # @everyone is not usable
    {"mention_role": "abc"},
    {"qotd_channel": "3999"},                 # voice channel
    {"qotd_channel": "424242"},               # unknown channel
    {"bot_language": "es"},  # unsupported language
    {"mention_everyone": "yes"},
    {"mention_here": 1},
])
def test_invalid_changes_are_rejected(body):
    with pytest.raises(api.ApiError) as error:
        api.validate_changes(_guild(), body, _row())
    assert error.value.status == 400


def test_clearable_settings_accept_null():
    fields = api.validate_changes(_guild(), {"qotd_channel": None, "mention_role": None}, _row(role_id=2002))
    assert fields == {"qotd_channel_id": None, "role_id": None}


# --- rate limit -------------------------------------------------------------

def test_rate_limiter_blocks_after_the_limit_and_recovers():
    api._writes.clear()
    limit, window = api.WRITE_LIMIT
    assert not any(api.rate_limited("u", now=100 + i * 0.1) for i in range(limit))
    assert api.rate_limited("u", now=110)
    assert not api.rate_limited("u", now=110 + window)
    assert not api.rate_limited("other", now=110)


# --- access levels and channel permissions -------------------------------------

import asyncio  # noqa: E402


def _member(*role_ids):
    return SimpleNamespace(roles=[SimpleNamespace(id=rid) for rid in role_ids])


def _guild_with_members(owner_id=1, cached=None, fetched=None, allowed_role=2001):
    guild = MagicMock()
    guild.id = GUILD_ID
    guild.owner_id = owner_id
    guild.get_member.side_effect = lambda uid: (cached or {}).get(uid)

    async def fetch_member(uid):
        if fetched is None or uid not in fetched:
            raise disnake.NotFound(MagicMock(status=404, reason="x"), "unknown member")
        return fetched[uid]

    guild.fetch_member = fetch_member
    return guild, _row(allowed_role_id=allowed_role)


def _access(user_id, guild, settings):
    api._member_roles.clear()
    return asyncio.run(api.get_access(user_id, guild, settings))


def test_owner_and_bot_owner_get_full_access():
    guild, settings = _guild_with_members(owner_id=7)
    assert _access(7, guild, settings) == "owner"
    assert _access(api.BOT_OWNER_ID, guild, settings) == "owner"


def test_allowed_role_holders_are_moderators_even_when_not_cached():
    guild, settings = _guild_with_members(cached={9: _member(2001)})
    assert _access(9, guild, settings) == "moderator"
    guild, settings = _guild_with_members(fetched={9: _member(5, 2001)})
    assert _access(9, guild, settings) == "moderator"


def test_everyone_else_gets_no_access():
    guild, settings = _guild_with_members(cached={9: _member(5)})
    assert _access(9, guild, settings) is None
    guild, settings = _guild_with_members()            # not a member at all
    assert _access(9, guild, settings) is None
    guild, settings = _guild_with_members(cached={9: _member(2001)}, allowed_role=None)
    assert _access(9, guild, settings) is None


class _Request(dict):
    """Just enough of an aiohttp request for the access checks."""

    def __init__(self, bot, guild_id, user_id):
        super().__init__(user={"uid": str(user_id)})
        self.app = {"bot": bot}
        self.match_info = {"guild_id": str(guild_id)}


def test_moderators_cannot_use_owner_only_endpoints(monkeypatch):
    guild, settings = _guild_with_members(cached={9: _member(2001)})
    bot = MagicMock()
    bot.get_guild.return_value = guild

    async def fake_settings(guild_id):
        return settings

    monkeypatch.setattr(api, "get_settings", fake_settings)
    api._member_roles.clear()
    request = _Request(bot, GUILD_ID, 9)
    assert asyncio.run(api._guild_for(request, "staff"))[1] == "moderator"
    with pytest.raises(api.ApiError) as caught:
        asyncio.run(api._guild_for(request, "owner"))
    assert caught.value.status == 403

    stranger = _Request(bot, GUILD_ID, 10)
    with pytest.raises(api.ApiError) as caught:
        asyncio.run(api._guild_for(stranger, "staff"))
    assert caught.value.status == 404


def test_channels_the_bot_cannot_post_in_are_refused():
    guild = _guild()
    channel = guild.get_channel(3001)
    channel.permissions_for.return_value = SimpleNamespace(
        view_channel=True, send_messages=False, create_public_threads=True, send_messages_in_threads=True,
    )
    with pytest.raises(api.ApiError) as caught:
        api.validate_changes(guild, {"qotd_channel": "3001"}, _row(qotd_channel_id=None))
    assert caught.value.code == "channel_no_access"
    assert "send_messages" in caught.value.message


def test_missing_thread_permissions_are_only_reported():
    guild = _guild()
    channel = guild.get_channel(3001)
    channel.permissions_for.return_value = SimpleNamespace(
        view_channel=True, send_messages=True, create_public_threads=False, send_messages_in_threads=True,
    )
    assert api.validate_changes(guild, {"qotd_channel": "3001"}, _row(qotd_channel_id=None)) == {"qotd_channel_id": 3001}
    assert api.missing_permissions(guild, channel) == ["create_public_threads"]


def test_query_numbers_are_clamped():
    request = SimpleNamespace(query={"limit": "9999", "offset": "-5", "bad": "x"})
    assert api._int_query(request, "limit", 25, 1, 50) == 50
    assert api._int_query(request, "offset", 0, 0, 100) == 0
    assert api._int_query(request, "bad", 25, 1, 50) == 25
    assert api._int_query(request, "missing", 25, 1, 50) == 25


def test_announcement_channel_is_optional_and_validated_with_embed_permission():
    guild = _guild(channels=(3001, 3002))
    channel = guild.get_channel(3002)
    channel.permissions_for.return_value = SimpleNamespace(view_channel=True, send_messages=True, embed_links=True)
    fields = api.validate_changes(guild, {"announcement_channel": "3002"}, _row())
    assert fields == {"announcement_channel_id": 3002}
    assert api.validate_changes(guild, {"announcement_channel": None}, _row(announcement_channel_id=3002)) == {"announcement_channel_id": None}


def test_announcement_payload_accepts_optional_embed_extras():
    payload = api._validate_announcement_payload({
        "title": "Release",
        "description": "A new update is available.",
        "color": "#8b5cf6",
        "fields": [{"name": "Website", "value": "https://example.org", "inline": True}],
    })
    assert payload["title"] == "Release"
    assert payload["color"] == 0x8B5CF6
    assert payload["image"] is None
    assert payload["fields"][0]["inline"] is True


def test_announcement_payload_requires_title_or_description():
    with pytest.raises(api.ApiError) as error:
        api._validate_announcement_payload({"color": "#ffffff"})
    assert error.value.code == "announcement_content_required"


def test_announcement_payload_rejects_non_https_image_urls():
    with pytest.raises(api.ApiError) as error:
        api._validate_announcement_payload({"title": "Hi", "image": "http://example.org/a.png"})
    assert error.value.code == "invalid_announcement_url"


def test_profile_privacy_uses_dashboard_write_rate_limit(monkeypatch):
    user_id = "profile-rate-limit-test"
    api._writes.pop(user_id, None)
    monkeypatch.setattr(api, "WRITE_LIMIT", (2, 60))
    assert not api.rate_limited(user_id, now=100)
    assert not api.rate_limited(user_id, now=101)
    assert api.rate_limited(user_id, now=102)
    # Expired writes no longer block a later update.
    assert not api.rate_limited(user_id, now=161)
    api._writes.pop(user_id, None)
