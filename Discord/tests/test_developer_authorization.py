# Copyright (c) 2026 Quello. All rights reserved.
from types import SimpleNamespace

from core.developer_authorization import build_developer_team_snapshot


def enum(name):
    return SimpleNamespace(name=name)


def test_team_snapshot_counts_only_accepted_roles_and_pending_invites():
    team = SimpleNamespace(
        owner_id=123,
        members=[
            SimpleNamespace(membership_state=enum("accepted"), role=enum("admin")),
            SimpleNamespace(membership_state=enum("accepted"), role=enum("developer")),
            SimpleNamespace(membership_state=enum("accepted"), role=enum("read_only")),
            SimpleNamespace(membership_state=enum("invited"), role=enum("developer")),
        ],
    )

    result = build_developer_team_snapshot(team, 123)

    assert result["team_detected"] is True
    assert result["owner_matches_bot_owner"] is True
    assert result["members_retrieved"] == 4
    assert result["accepted_members"] == 3
    assert result["pending_invitations"] == 1
    assert result["accepted_roles"] == {
        "admin": 1, "developer": 1, "read_only": 1, "other": 0
    }


def test_missing_team_does_not_claim_owner_verification():
    result = build_developer_team_snapshot(None, 123)

    assert result["team_detected"] is False
    assert result["owner_matches_bot_owner"] is False
    assert result["members_retrieved"] == 0


# --- Admin Panel role mapping -------------------------------------------------

from core.developer_authorization import (  # noqa: E402
    CONSOLE_ROLES,
    build_developer_team_role_map,
    has_console_access,
)


def disnake_member(user_id, state, role):
    """Disnake's TeamMember is a user object: the ID is ``member.id``, no ``.user``."""
    return SimpleNamespace(id=user_id, membership_state=enum(state), role=enum(role))


def payload_member(user_id, state, role):
    return SimpleNamespace(user=SimpleNamespace(id=user_id), membership_state=enum(state), role=enum(role))


def test_admin_and_developer_are_mapped_for_disnake_team_members():
    team = SimpleNamespace(owner_id=10, members=[
        disnake_member(10, "accepted", "admin"),
        disnake_member(11, "accepted", "admin"),
        disnake_member(12, "accepted", "developer"),
        disnake_member(13, "accepted", "read_only"),
        disnake_member(14, "invited", "developer"),
    ])
    assert build_developer_team_role_map(team, 1) == {"10": "owner", "11": "admin", "12": "developer"}


def test_members_exposing_user_id_are_mapped_too():
    team = SimpleNamespace(owner_id=10, members=[payload_member(12, "accepted", "developer")])
    assert build_developer_team_role_map(team, 1) == {"10": "owner", "12": "developer"}


def test_bot_owner_is_left_to_the_caller_and_no_team_means_no_roles():
    team = SimpleNamespace(owner_id=1, members=[disnake_member(1, "accepted", "admin")])
    assert "1" not in build_developer_team_role_map(team, 1)
    assert build_developer_team_role_map(None, 1) == {}


def test_all_four_console_roles_have_access_and_everyone_else_does_not():
    assert CONSOLE_ROLES == {"bot_owner", "owner", "admin", "developer"}
    for role in CONSOLE_ROLES:
        assert has_console_access(role)
    for role in (None, "", "read_only", "moderator", 5):
        assert not has_console_access(role)


# --- Developer Team roster for the Admin Panel -------------------------------

from core.developer_authorization import build_developer_team_roster  # noqa: E402


def named_member(user_id, name, state, role, global_name=None):
    return SimpleNamespace(
        id=user_id, name=name, global_name=global_name,
        membership_state=enum(state), role=enum(role),
    )


def test_roster_lists_name_role_and_pending_status_sorted():
    team = SimpleNamespace(owner_id=10, members=[
        named_member(13, "zed", "accepted", "developer"),
        named_member(14, "pending_dev", "invited", "developer"),
        named_member(11, "adm", "accepted", "admin", global_name="Admin Display"),
        named_member(10, "boss", "accepted", "admin"),
        named_member(15, "reader", "accepted", "read_only"),
    ])
    roster = build_developer_team_roster(team)
    assert [(m["name"], m["role"], m["status"]) for m in roster] == [
        ("boss", "owner", "accepted"),
        ("Admin Display", "admin", "accepted"),
        ("zed", "developer", "accepted"),
        ("pending_dev", "developer", "invited"),
        ("reader", "read_only", "accepted"),
    ]
    assert all(set(m) == {"id", "name", "role", "status"} for m in roster)


def test_roster_without_a_team_is_empty():
    assert build_developer_team_roster(None) == []
    assert build_developer_team_roster(SimpleNamespace(owner_id=1, members=[])) == []
