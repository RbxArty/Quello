# Copyright (c) 2026 Quello. All rights reserved.
"""Bot Owner only: remove Quello from any server, announcing the reason first."""
import logging

import disnake
from disnake.ext import commands

from audit import record_denied, record_event
from config import BOT_OWNER_ID
from locales import get_guild_language, get_text

logger = logging.getLogger(__name__)


async def _resolve_owner(bot, guild):
    """Return the guild owner user, resolving through cache or the API."""
    owner = guild.owner
    if owner is None and guild.owner_id:
        owner = bot.get_user(guild.owner_id)
    if owner is None and guild.owner_id:
        try:
            owner = await bot.fetch_user(guild.owner_id)
        except disnake.HTTPException:
            logger.info("force_leave: could not resolve owner of guild %s", guild.id)
    return owner


async def announce_and_leave(bot, guild, reason, owner_reason=None,
                             announce_key="force_leave_announce",
                             owner_dm_key="force_leave_owner_dm") -> dict:
    """Post the reason in the Community Updates channel and DM the server owner, then leave.

    When the community updates channel is not configured, the reason goes to
    the server owner's DM only. ``owner_reason`` overrides the DM reason text
    (used for English-only DMs). ``announce_key``/``owner_dm_key`` choose the
    message templates: "at the request of the bot owner" wording belongs to
    /force_leave ONLY — the automatic inactivity leave passes the inactivity
    keys. Returns {"channel": bool, "owner": bool}.
    Shared by the /force_leave command and the Admin Panel API endpoint.
    """
    language = await get_guild_language(guild.id)
    result = {"channel": False, "owner": False}

    channel = guild.public_updates_channel
    if channel is not None:
        try:
            await channel.send(get_text(language, announce_key, reason=reason))
            result["channel"] = True
        except (disnake.Forbidden, disnake.HTTPException):
            logger.info("force_leave: could not announce in guild %s", guild.id)

    owner = await _resolve_owner(bot, guild)
    if owner is not None:
        try:
            await owner.send(
                get_text("en", owner_dm_key, guild=guild.name, reason=owner_reason or reason)
            )
            result["owner"] = True
        except (disnake.Forbidden, disnake.HTTPException):
            logger.info("force_leave: could not DM the owner of guild %s", guild.id)
    else:
        logger.info("force_leave: no resolvable owner for guild %s", guild.id)

    try:
        await guild.leave()
    except disnake.HTTPException:
        logger.exception("force_leave: could not leave guild %s", guild.id)
    return result


def setup_force_leave(bot):
    @bot.slash_command(
        name="force_leave",
        description="Quello bot owner only: leave a server after announcing the reason (DM only)",
        contexts=disnake.InteractionContextTypes(bot_dm=True),
    )
    async def force_leave(
        inter: disnake.ApplicationCommandInteraction,
        server_id: str = commands.Param(description="ID of the server Quello should leave"),
        reason: str = commands.Param(description="Reason shown to the server's community and owner", max_length=300),
    ):
        await inter.response.defer(ephemeral=True)
        if inter.author.id != BOT_OWNER_ID:
            await record_denied(inter, name="force_leave", details="Non-owner attempted force_leave.")
            await inter.edit_original_response(content=get_text("en", "force_leave_deny"))
            return

        guild = bot.get_guild(int(server_id)) if server_id.isdigit() else None
        if guild is None:
            await inter.edit_original_response(content=get_text("en", "force_leave_not_found"))
            return

        language = await get_guild_language(guild.id)
        await record_event(
            guild_id=guild.id, interaction_type="command", name="force_leave",
            status="success", user_id=inter.author.id,
            details=f"Bot left the server (via DM); reason={reason[:200]}",
        )
        result = await announce_and_leave(bot, guild, reason)

        lines = [get_text(language, "force_leave_done", guild=guild.name)]
        lines.append(
            get_text(language, "force_leave_channel_ok")
            if result["channel"]
            else get_text(language, "force_leave_no_channel")
        )
        lines.append(
            get_text(language, "force_leave_owner_ok")
            if result["owner"]
            else get_text(language, "force_leave_owner_fail")
        )
        await inter.edit_original_response(content="\n".join(lines))
