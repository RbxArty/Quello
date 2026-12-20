# Copyright (c) 2026 Quello. All rights reserved.
"""Admin Panel access (four roles) and Technical Work Mode in the website API."""
import asyncio
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import dashboard_api as api  # noqa: E402

SECRET = "unit-test-secret"
CONSOLE_USERS = ((None, "bot_owner"), (11, "owner"), (12, "admin"), (13, "developer"))


class _Request(dict):
    def __init__(self, user_id, role, body=None, method="GET", path="/api/creator/overview"):
        super().__init__(user={"uid": str(user_id)}, developer_team_role=role)
        self.app = {"bot": MagicMock()}
        self.method = method
        self.path = path
        self.headers = {}
        self._body = body

    async def json(self):
        return self._body


def _uid(value):
    return api.BOT_OWNER_ID if value is None else value


def _payload(response):
    data = getattr(response, "data", None)
    return data if data is not None else json.loads(response.body)


@pytest.fixture
def work_state(monkeypatch):
    store = {}

    async def fake_get(key, default=None):
        return store.get(key, default)

    async def fake_set(key, value):
        store[key] = dict(value)

    monkeypatch.setattr(api, "get_global_state", fake_get)
    monkeypatch.setattr(api, "set_global_state", fake_set)
    # The TTL-cached refresh must re-read the fake store on every call here.
    monkeypatch.setattr(api, "_TW_LAST_DB_READ", {"at": 0.0})
    api.TECHNICAL_WORK.update(enabled=False, reason="", ends_at=None, updated_at=None)
    yield store
    api.TECHNICAL_WORK.update(enabled=False, reason="", ends_at=None, updated_at=None)


def test_all_four_roles_pass_the_console_guard():
    for user, role in CONSOLE_USERS:
        api._require_console_access(_Request(_uid(user), role))


@pytest.mark.parametrize("role", [None, "", "read_only", "moderator"])
def test_everyone_else_is_refused(role):
    with pytest.raises(api.ApiError) as caught:
        api._require_console_access(_Request(99, role))
    assert caught.value.status == 403


def test_every_creator_endpoint_uses_the_shared_guard():
    source = (ROOT / "dashboard_api.py").read_text(encoding="utf-8")
    assert "_require_bot_owner" in source
    assert "_require_developer_team_member" not in source
    for name in ("overview", "diagnostics", "developer_overview", "technical_work", "sessions", "announcements",
                 "announcement_create", "announcement_edit", "announcement_delete"):
        body = source.split(f"async def api_creator_{name}(request):", 1)[1].split("\nasync def ", 1)[0]
        assert "_require_console_access(request)" in body, name


def test_admin_and_developer_can_manage_announcements_and_work_mode(work_state):
    for user, role in CONSOLE_USERS:
        request = _Request(_uid(user), role, body={"enabled": True, "reason": "Maintenance"}, method="PATCH")
        assert asyncio.run(api.api_creator_technical_work(request)).status == 200
    assert api.TECHNICAL_WORK["enabled"] is True


def test_technical_work_duration_reason_and_validation(work_state):
    request = _Request(12, "admin", body={"enabled": True, "reason": "  Update  ", "duration_minutes": 30}, method="PATCH")
    before = int(time.time())
    state = _payload(asyncio.run(api.api_creator_technical_work(request)))["technical_work"]
    assert state["enabled"] and state["reason"] == "Update"
    assert before + 30 * 60 <= state["ends_at"] <= int(time.time()) + 30 * 60
    assert work_state["technical_work"]["enabled"] is True

    for body in ({"enabled": True, "reason": ""}, {"enabled": "yes"},
                 {"enabled": True, "reason": "x", "duration_minutes": 0},
                 {"enabled": True, "reason": "x", "duration_minutes": 10081},
                 {"enabled": True, "reason": "x", "duration_minutes": True},
                 {"enabled": True, "reason": "x", "ends_at": 5}):
        with pytest.raises(api.ApiError) as caught:
            asyncio.run(api.api_creator_technical_work(_Request(12, "admin", body=body, method="PATCH")))
        assert caught.value.status == 400, body

    off = _Request(13, "developer", body={"enabled": False}, method="PATCH")
    state = _payload(asyncio.run(api.api_creator_technical_work(off)))["technical_work"]
    assert state == {"enabled": False, "reason": "", "ends_at": None, "updated_at": state["updated_at"]}


def test_expired_technical_work_switches_itself_off(work_state):
    work_state["technical_work"] = {"enabled": True, "reason": "Old", "ends_at": int(time.time()) - 5, "updated_at": 1}
    state = asyncio.run(api.refresh_technical_work_state())
    assert state["enabled"] is False and state["ends_at"] is None
    assert work_state["technical_work"]["enabled"] is False


def test_middleware_pauses_regular_users_but_never_console_roles(work_state, monkeypatch):
    work_state["technical_work"] = {"enabled": True, "reason": "Upgrade", "ends_at": None, "updated_at": 1}
    monkeypatch.setattr(api, "DASHBOARD_SESSION_SECRET", SECRET)
    roles = {}

    async def fake_role(bot, user_id):
        return roles.get(int(user_id))

    async def active(sid, now=None):
        return True

    monkeypatch.setattr(api, "get_developer_team_role", fake_role)
    monkeypatch.setattr(api, "dashboard_session_is_active", active)

    async def handler(request):
        return api._json({"ok": True})

    def call(user_id, path, method="GET"):
        token = api.make_session({"id": user_id, "username": "u"}, SECRET, 7)
        request = _Request(user_id, None, path=path, method=method)
        request.pop("user"), request.pop("developer_team_role")
        request.headers = {"Authorization": "Bearer " + token}
        return asyncio.run(api.middleware(request, handler))

    roles.update({11: "owner", 12: "admin", 13: "developer", api.BOT_OWNER_ID: "bot_owner"})
    for user_id in roles:
        assert call(user_id, "/api/guilds").status == 200
        assert call(user_id, "/api/creator/overview").status == 200
    # Reads stay available so the dashboard can render the technical-work banner.
    stranger = call(99, "/api/guilds")
    assert stranger.status == 200
    # Only mutating requests are refused (503 technical_work); even admin-panel
    # reads pass the middleware (their handlers still enforce console access).
    assert call(99, "/api/guilds/123/counter/reset", method="POST").status == 503
    assert _payload(call(99, "/api/guilds/123/counter/reset", method="POST"))["error"] == "technical_work"
    assert call(99, "/api/creator/overview").status == 200
    assert call(99, "/api/me").status == 200


def test_api_me_reports_console_access_and_public_work_state(work_state):
    api.TECHNICAL_WORK.update(enabled=True, reason="Upgrade", ends_at=None)
    request = _Request(12, "admin")
    request["user"] = {"uid": "12", "name": "Dev", "avatar": None}
    data = _payload(asyncio.run(api.api_me(request)))
    assert data["access_role"] == "admin" and data["console_access"] is True
    assert data["technical_work"] == {"enabled": True, "reason": "Upgrade", "ends_at": None}
    request = _Request(99, None)
    request["user"] = {"uid": "99", "name": "Nobody", "avatar": None}
    request.app["bot"]._quello_team_role_cache = {"expires": time.monotonic() + 60, "roles": {}}
    assert _payload(asyncio.run(api.api_me(request)))["console_access"] is False


def test_session_ending_is_idempotent_and_supports_ending_all_of_a_user(monkeypatch):
    ended = {"s1": True}
    calls = []

    async def revoke(sid):
        calls.append(("one", sid))
        return ended.pop(sid, False)

    async def revoke_user(user_id):
        calls.append(("user", user_id))
        return 2

    monkeypatch.setattr(api, "revoke_dashboard_session", revoke)
    monkeypatch.setattr(api, "revoke_dashboard_sessions_for_user", revoke_user)

    def delete(body):
        return _payload(asyncio.run(api.api_creator_sessions(_Request(12, "admin", body=body, method="DELETE"))))

    # Every answer also says whether the whole session list was ended ("all").
    assert delete({"session_id": "s1"}) == {"revoked": True, "ended": 1, "all": False}
    assert delete({"session_id": "s1"}) == {"revoked": False, "ended": 0, "all": False}  # no false 404 on a double click
    assert delete({"user_id": "42"}) == {"revoked": True, "ended": 2, "all": False}
    with pytest.raises(api.ApiError) as caught:
        delete({})
    assert caught.value.status == 400
    with pytest.raises(api.ApiError):
        asyncio.run(api.api_creator_sessions(_Request(99, None, body={"session_id": "s1"}, method="DELETE")))


def test_team_endpoint_lists_members_for_every_console_role_only(monkeypatch):
    team = SimpleNamespace(owner_id=10, members=[
        SimpleNamespace(id=10, name="boss", global_name=None,
                        membership_state=SimpleNamespace(name="accepted"), role=SimpleNamespace(name="admin")),
        SimpleNamespace(id=14, name="pending", global_name=None,
                        membership_state=SimpleNamespace(name="invited"), role=SimpleNamespace(name="developer")),
    ])

    class Bot:
        # The roster also carries public profile cards, so the double needs the
        # user lookups the real bot has. Nobody is cached or fetchable here.
        def get_user(self, user_id):
            return None

        async def fetch_user(self, user_id):
            return None

        async def application_info(self):
            return SimpleNamespace(team=team)

    for user, role in CONSOLE_USERS:
        request = _Request(_uid(user), role)
        request.app = {"bot": Bot()}
        data = _payload(asyncio.run(api.api_creator_team(request)))
        assert [m["status"] for m in data["members"]] == ["accepted", "invited"]
        assert data["members"][0]["role"] == "owner" and data["team"] is True
    with pytest.raises(api.ApiError):
        asyncio.run(api.api_creator_team(_Request(99, None)))


def test_global_log_endpoints_are_bot_owner_only(monkeypatch):
    for endpoint in (api.api_creator_global_logs, api.api_creator_global_audit):
        with pytest.raises(api.ApiError) as caught:
            asyncio.run(endpoint(_Request(11, "owner")))
        assert caught.value.status == 403

    async def empty_rows(**kwargs):
        return []

    async def zero_count(**kwargs):
        return 0

    async def no_flush():
        return None

    monkeypatch.setattr(api, "get_global_logs", empty_rows)
    monkeypatch.setattr(api, "get_global_logs_count", zero_count)
    monkeypatch.setattr(api, "get_global_audit_logs", empty_rows)
    monkeypatch.setattr(api, "get_global_audit_logs_count", zero_count)
    monkeypatch.setattr(api, "flush_audit_queue", no_flush)
    request = _Request(api.BOT_OWNER_ID, "bot_owner")
    request.query = {}
    request.app["bot"].get_guild.return_value = None
    assert _payload(asyncio.run(api.api_creator_global_logs(request))) == {"total": 0, "items": []}
    assert _payload(asyncio.run(api.api_creator_global_audit(request))) == {"total": 0, "items": []}


def test_dashboard_counter_reset_resets_global_counter_and_preserves_history(monkeypatch):
    guild = SimpleNamespace(id=777)
    async def owner_guild(request, need="view"):
        assert need == "owner"
        return guild, "owner"
    async def settings(request):
        return {"bot_language": "fr"}
    async def noop(*args, **kwargs):
        return None
    monkeypatch.setattr(api, "_guild_for", owner_guild)
    monkeypatch.setattr(api, "_settings_or_409", settings)
    monkeypatch.setattr(api, "_write_guard", lambda uid: None)
    monkeypatch.setattr(api, "reset_qotd_counter", noop)
    monkeypatch.setattr(api, "add_log", noop)
    monkeypatch.setattr(api, "record_event", noop)
    request = _Request(api.BOT_OWNER_ID, "bot_owner")
    response = asyncio.run(api.api_counter_reset(request))
    payload = _payload(response)
    # The reset always covers the whole server; the answer names that scope and
    # no longer echoes the server language.
    assert payload == {"reset": True, "scope": "global", "history_preserved": True}


def test_dashboard_logs_reset_only_deletes_normal_logs(monkeypatch):
    guild = SimpleNamespace(id=778)
    async def owner_guild(request, need="view"):
        assert need == "owner"
        return guild, "owner"
    async def deleted(guild_id):
        assert guild_id == 778
        return 4
    async def audit_record(**kwargs):
        assert kwargs["name"] == "normal_logs_reset"
        assert "Audit Logs were not modified" in kwargs["details"]
    monkeypatch.setattr(api, "_guild_for", owner_guild)
    monkeypatch.setattr(api, "_write_guard", lambda uid: None)
    monkeypatch.setattr(api, "delete_logs", deleted)
    monkeypatch.setattr(api, "record_event", audit_record)
    request = _Request(api.BOT_OWNER_ID, "bot_owner")
    payload = _payload(asyncio.run(api.api_logs_reset(request)))
    assert payload == {"deleted": 4, "audit_logs_preserved": True}
