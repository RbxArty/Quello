# Copyright (c) 2026 Quello. All rights reserved.
"""Discord Developer Team role normalization for Admin Panel authorization.

Only the verified team owner and accepted Admin/Developer members are mapped.
Pending invitations and Read-only members never receive privileged roles.
BOT_OWNER_ID remains an independent global Bot Owner identity.

Admin Panel access is granted to exactly four roles: the Bot Owner
(BOT_OWNER_ID), the verified Developer Team Owner and accepted Team members
with the Admin or Developer role. All four get System Overview, Announcements,
Owner Actions and Developer Actions.
"""
from __future__ import annotations

from typing import Any

# Roles produced by the API layer (``bot_owner`` for BOT_OWNER_ID, ``owner``
# for the verified Team Owner, ``admin``/``developer`` for accepted members).
CONSOLE_ROLES = frozenset({"bot_owner", "owner", "admin", "developer"})


def has_console_access(role: Any) -> bool:
    """True when ``role`` may use every Admin Panel area."""
    return isinstance(role, str) and role in CONSOLE_ROLES


def _member_user_id(member: Any) -> int | None:
    """Return a Team member's Discord user ID.

    Disnake's ``TeamMember`` *is* a user object (it subclasses ``BaseUser``), so
    the ID lives on ``member.id`` and there is no ``member.user``. Raw payloads
    and some library versions expose ``member.user.id`` instead; accept both so
    Admin and Developer members are never silently dropped.
    """
    for candidate in (member, getattr(member, "user", None)):
        raw = getattr(candidate, "id", None)
        if raw is None:
            continue
        try:
            return int(raw)
        except (TypeError, ValueError):
            continue
    return None


def _enum_name(value: Any) -> str:
    """Return a stable lowercase enum label across Disnake enum versions."""
    name = getattr(value, "name", None)
    if isinstance(name, str) and name:
        return name.lower()
    raw = getattr(value, "value", value)
    if isinstance(raw, str):
        return raw.lower().rsplit(".", 1)[-1]
    return str(value).lower().rsplit(".", 1)[-1]


_ROLE_ORDER = {"owner": 0, "admin": 1, "developer": 2}


def _member_display_name(member: Any, fallback: Any) -> str:
    for attr in ("global_name", "display_name", "name"):
        value = getattr(member, attr, None)
        if isinstance(value, str) and value.strip():
            return value.strip()[:80]
    return str(fallback)


def build_developer_team_roster(team: Any) -> list[dict[str, str]]:
    """List the Discord Developer Team for the Admin Panel.

    Each entry has the member's name, role (``owner``, ``admin``, ``developer``,
    ``read_only``) and membership status (``accepted`` or ``invited`` for a
    pending invitation). The team owner is always shown as ``owner``. Sorted by
    role, accepted before pending, then by name.
    """
    if team is None:
        return []
    owner_id = getattr(team, "owner_id", None)
    owner_key = str(owner_id) if owner_id is not None else None
    roster: list[dict[str, str]] = []
    for member in list(getattr(team, "members", None) or []):
        member_id = _member_user_id(member)
        if member_id is None:
            continue
        status = _enum_name(getattr(member, "membership_state", None))
        role = "owner" if owner_key == str(member_id) else _enum_name(getattr(member, "role", None))
        roster.append({
            "id": str(member_id),
            "name": _member_display_name(member, member_id),
            "role": role,
            "status": status if status in {"accepted", "invited"} else "invited",
        })
    roster.sort(key=lambda item: (
        _ROLE_ORDER.get(item["role"], 3), item["status"] != "accepted", item["name"].casefold(),
    ))
    return roster


def build_developer_team_snapshot(team: Any, bot_owner_id: int) -> dict[str, Any]:
    """Summarize Team metadata without exposing member IDs or names."""
    if team is None:
        return {
            "team_detected": False,
            "owner_matches_bot_owner": False,
            "members_retrieved": 0,
            "accepted_members": 0,
            "pending_invitations": 0,
            "accepted_roles": {"admin": 0, "developer": 0, "read_only": 0, "other": 0},
        }

    members = list(getattr(team, "members", None) or [])
    try:
        team_owner_id = int(getattr(team, "owner_id"))
        owner_matches = team_owner_id == int(bot_owner_id)
    except (TypeError, ValueError, AttributeError):
        owner_matches = False

    accepted = []
    invited = 0
    for member in members:
        state = _enum_name(getattr(member, "membership_state", "unknown"))
        if state == "accepted":
            accepted.append(member)
        elif state in {"invited", "pending"}:
            invited += 1

    role_counts = {"admin": 0, "developer": 0, "read_only": 0, "other": 0}
    for member in accepted:
        role = _enum_name(getattr(member, "role", "unknown"))
        role_counts[role if role in {"admin", "developer", "read_only"} else "other"] += 1

    return {
        "team_detected": True,
        "owner_matches_bot_owner": owner_matches,
        "members_retrieved": len(members),
        "accepted_members": len(accepted),
        "pending_invitations": invited,
        "accepted_roles": role_counts,
    }


def build_developer_team_role_map(team: Any, bot_owner_id: int) -> dict[str, str]:
    """Build the trusted Discord Team role map used by Admin Panel auth.

    The configured BOT_OWNER_ID is always handled separately by the caller.
    The verified Developer Team Owner maps to ``owner`` and accepted Admin and
    Developer members map to ``admin`` / ``developer``; all of them may use the
    Admin Panel (see ``CONSOLE_ROLES``). Read-only and pending/invited
    members are deliberately omitted.
    """
    if team is None:
        return {}
    roles: dict[str, str] = {}
    try:
        owner_id = int(getattr(team, "owner_id"))
    except (TypeError, ValueError, AttributeError):
        return {}

    for member in list(getattr(team, "members", None) or []):
        if _enum_name(getattr(member, "membership_state", None)) != "accepted":
            continue
        member_id = _member_user_id(member)
        role = _enum_name(getattr(member, "role", None))
        if member_id is not None and member_id != int(bot_owner_id) and role in {"admin", "developer"}:
            roles[str(member_id)] = role
    # The Team Owner role takes precedence even if Discord also includes the
    # owner in the members collection with a generic Admin role.
    if owner_id != int(bot_owner_id):
        roles[str(owner_id)] = "owner"
    return roles


async def log_developer_team_diagnostics(client: Any, logger: Any, bot_owner_id: int) -> None:
    """Fetch application team metadata and log aggregate diagnostics only."""
    try:
        app_info = await client.application_info()
        team = getattr(app_info, "team", None)
        snapshot = build_developer_team_snapshot(team, bot_owner_id)

        if not snapshot["team_detected"]:
            logger.info("[AUTH] Developer Team: NOT CONFIGURED.")
            logger.info("[AUTH] BOT_OWNER_ID: PRESERVED.")
            return

        logger.info("[AUTH] Developer Team detected.")
        owner_match = snapshot["owner_matches_bot_owner"]
        logger.info(
            "[AUTH] Team owner matches BOT_OWNER_ID: %s.",
            "YES" if owner_match else "NO / NOT VERIFIED",
        )
        logger.info("[AUTH] Members retrieved: %s.", snapshot["members_retrieved"])
        logger.info("[AUTH] Accepted members: %s.", snapshot["accepted_members"])
        logger.info("[AUTH] Pending invitations: %s.", snapshot["pending_invitations"])
        roles = snapshot["accepted_roles"]
        logger.info(
            "[AUTH] Accepted roles: admin=%s, developer=%s, read_only=%s, other=%s.",
            roles["admin"], roles["developer"], roles["read_only"], roles["other"],
        )
        logger.info("[AUTH] BOT_OWNER_ID: PRESERVED.")
        resolved = build_developer_team_role_map(team, bot_owner_id)
        counts = {name: sum(1 for value in resolved.values() if value == name) for name in ("owner", "admin", "developer")}
        logger.info(
            "[AUTH] Admin Panel roles resolved: owner=%s, admin=%s, developer=%s.",
            counts["owner"], counts["admin"], counts["developer"],
        )
        if roles["admin"] + roles["developer"] != counts["admin"] + counts["developer"]:
            logger.warning("[AUTH] Some accepted Admin/Developer members could not be mapped to a user ID.")
    except Exception:
        # Fail closed; never interfere with the BOT_OWNER_ID checks or prevent
        # the bot from starting.
        logger.exception(
            "[AUTH] Developer Team verification unavailable; "
            "team privileges are denied, BOT_OWNER_ID authorization is unchanged."
        )
