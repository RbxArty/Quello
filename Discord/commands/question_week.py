# Copyright (c) 2026 Quello. All rights reserved.
import logging

import disnake
from disnake.ext import commands

from audit import record_success
from database import get_question_of_week
from locales import get_interaction_language, get_text

logger = logging.getLogger(__name__)


def setup_commands(bot):
    @bot.slash_command(name="question_week", description="Show the most answered QOTD this week")
    async def question_week(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer()
        language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(language, "server_only"))
            return
        try:
            row = await get_question_of_week(inter.guild.id)
        except Exception:
            logger.exception("Question of the week lookup failed")
            await inter.edit_original_response(content=get_text(language, "stats_failed"))
            return
        if row is None:
            await inter.edit_original_response(content=get_text(language, "week_question_empty"))
            return
        title = get_text(row["language"] or language, "qotd_title", number=row["qotd_number"] or row["id"])
        embed = disnake.Embed(
            title=get_text(language, "week_question_title"),
            description=f"{title}\n\n> {row['question']}",
        )
        embed.add_field(name=get_text(language, "week_question_responses"), value=str(row["responses"]))
        await record_success(inter, name="question_week", details="Question of the week viewed.")
        await inter.edit_original_response(embed=embed)
