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
    @bot.slash_command(name="maintenance", contexts=disnake.InteractionContextTypes(guild=True), description="Enable or disable QOTD maintenance mode")
    async def maintenance(inter: disnake.ApplicationCommandInteraction, enabled: bool = commands.Param(description="Enable maintenance mode")):
        await inter.response.defer(ephemeral=True)
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(language, "server_only")); return
        if not can_manage_server_settings(inter):
            await record_denied(inter, name="maintenance", details="Permission denied.")
            await inter.edit_original_response(content=get_text(language, "admin_or_owner_only")); return
        settings = await get_settings(inter.guild.id)
        if settings is None:
            await inter.edit_original_response(content=get_text(language, "bot_not_configured")); return
        await set_server_qotd_state(inter.guild.id, maintenance_enabled=enabled)
        await add_log(inter.guild.id, "maintenance", inter.author.id, details=get_text(language, "maintenance_enabled" if enabled else "maintenance_disabled"))
        await record_success(inter, name="maintenance", details=get_text(language, "maintenance_enabled" if enabled else "maintenance_disabled"))

        await inter.edit_original_response(content=get_text(language, "maintenance_enabled" if enabled else "maintenance_disabled"))
