# Copyright (c) 2026 Quello. All rights reserved.
from types import SimpleNamespace

from permissions import can_manage_server_settings


def interaction(*, author_id=10, owner_id=20, administrator=False, guild=True):
    guild_obj = SimpleNamespace(owner_id=owner_id) if guild else None
    author = SimpleNamespace(
        id=author_id,
        guild_permissions=SimpleNamespace(administrator=administrator),
    )
    return SimpleNamespace(author=author, guild=guild_obj)


def test_bot_owner_is_allowed(monkeypatch):
    import permissions
    monkeypatch.setattr(permissions, "BOT_OWNER_ID", 10)
    assert can_manage_server_settings(interaction()) is True


def test_server_owner_is_allowed():
    assert can_manage_server_settings(interaction(author_id=20)) is True


def test_discord_administrator_is_allowed():
    assert can_manage_server_settings(interaction(administrator=True)) is True


def test_regular_member_is_denied():
    assert can_manage_server_settings(interaction()) is False


def test_administrator_without_guild_is_denied():
    assert can_manage_server_settings(interaction(administrator=True, guild=False)) is False
