# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake
from disnake.ext import commands
from permissions import can_manage_server_settings
from database import get_settings, set_server_qotd_state, add_log
from locales import get_text, get_interaction_language

from audit import record_success, record_denied

logger = logging.getLogger(__name__)

def setup_commands(bot):
    @bot.slash_command(name="lock", contexts=disnake.InteractionContextTypes(guild=True), description="Lock or unlock QOTD creation")
    async def lock(inter: disnake.ApplicationCommandInteraction, enabled: bool = commands.Param(description="Enable QOTD lock")):
        await inter.response.defer(ephemeral=True)
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(language, "server_only")); return
        if not can_manage_server_settings(inter):
            await record_denied(inter, name="lock", details="Permission denied.")
            await inter.edit_original_response(content=get_text(language, "admin_or_owner_only")); return
        settings = await get_settings(inter.guild.id)
        if settings is None:
            await inter.edit_original_response(content=get_text(language, "bot_not_configured")); return
        await set_server_qotd_state(inter.guild.id, lock_enabled=enabled)
        await add_log(inter.guild.id, "lock", inter.author.id, details=get_text(language, "lock_enabled" if enabled else "lock_disabled"))
        await record_success(inter, name="lock", details=get_text(language, "lock_enabled" if enabled else "lock_disabled"))

        await inter.edit_original_response(content=get_text(language, "lock_enabled" if enabled else "lock_disabled"))
