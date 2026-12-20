# Copyright (c) 2026 Quello. All rights reserved.
import logging

import disnake
from disnake.ext import commands

from audit import record_success
from database import get_member_qotd_stats
from locales import get_interaction_language, get_text

logger = logging.getLogger(__name__)


def setup_commands(bot):
    @bot.slash_command(name="me", description="Show your personal QOTD participation statistics")
    async def qotd_me(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer()
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(language, "server_only"))
            return
        try:
            stats = await get_member_qotd_stats(inter.guild.id, inter.author.id)
        except Exception:
            logger.exception("Personal QOTD statistics failed")
            await inter.edit_original_response(content=get_text(language, "stats_failed"))
            return
        embed = disnake.Embed(
            title=get_text(language, "me_title"),
            description=get_text(language, "me_description", user=inter.author.mention),
        )
        embed.add_field(name=get_text(language, "me_answers"), value=str(stats["answers"]))
        embed.add_field(name=get_text(language, "me_created"), value=str(stats["created"]))
        embed.add_field(name=get_text(language, "me_streak"), value=get_text(language, "me_streak_days", value=stats["current_streak"]))
        await record_success(inter, name="me", details="Personal QOTD statistics viewed.")
        await inter.edit_original_response(embed=embed)
