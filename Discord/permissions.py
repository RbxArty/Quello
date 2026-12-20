# Copyright (c) 2026 Quello. All rights reserved.
import json

from config import BOT_OWNER_ID


def is_bot_owner_or_server_owner(inter) -> bool:
    """Return True for the bot owner or the current Discord server owner."""
    if inter.author.id == BOT_OWNER_ID:
        return True

    return inter.guild is not None and inter.author.id == inter.guild.owner_id


def get_allowed_role_ids(settings):
    """Return the single allowed manager role as a set (empty when unset)."""
    configured = settings["allowed_role_ids"]
    if configured:
        try:
            values = json.loads(configured) if isinstance(configured, str) else configured
            role_ids = {int(value) for value in values or []}
            if role_ids:
                return role_ids
        except (TypeError, ValueError, json.JSONDecodeError):
            pass
    legacy = settings["allowed_role_id"]
    return {int(legacy)} if legacy is not None else set()


def can_manage_qotd(inter, settings) -> bool:
    """Shared authorization rule for QOTD management commands."""
    if is_bot_owner_or_server_owner(inter):
        return True
    allowed_ids = get_allowed_role_ids(settings)
    member_roles = {int(role.id) for role in getattr(inter.author, "roles", ())}
    return bool(allowed_ids.intersection(member_roles))


def can_manage_server_settings(inter) -> bool:
    """Allow the bot owner, current server owner, or a Discord Administrator.

    This permission is intentionally limited to server configuration commands
    that explicitly call this helper.
    """
    if is_bot_owner_or_server_owner(inter):
        return True
    if inter.guild is None:
        return False
    return bool(getattr(getattr(inter.author, "guild_permissions", None), "administrator", False))
