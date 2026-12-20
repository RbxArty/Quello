# Copyright (c) 2026 Quello. All rights reserved.
import logging

import disnake

from commands.site_links import site_link_view
from audit import record_success
from database import (
    get_global_qotd_creator_leaderboard,
    get_global_qotd_responder_leaderboard,
    get_global_qotd_streak_leaderboard,
)
from locales import get_interaction_language, get_text

logger = logging.getLogger(__name__)


def _ranking_lines(rows, user_key, value_key, label):
    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for position, row in enumerate(rows, start=1):
        prefix = medals[position - 1] if position <= 3 else f"**{position}.**"
        lines.append(f"{prefix} <@{int(row[user_key])}> — **{int(row[value_key])}** {label}")
    return "\n".join(lines)


def setup_commands(bot):
    @bot.slash_command(
        name="global_leaderboard",
        description="Show global Quello QOTD creator, responder and streak rankings",
    )
    async def global_leaderboard(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer()
        language = await get_interaction_language(inter)
        try:
            creators = await get_global_qotd_creator_leaderboard(limit=10)
            responders = await get_global_qotd_responder_leaderboard(limit=10)
            streaks = await get_global_qotd_streak_leaderboard(limit=10)
        except Exception:
            logger.exception("Global leaderboard query failed")
            await inter.edit_original_response(
                content=get_text(language, "global_leaderboard_failed")
            )
            return

        embed = disnake.Embed(
            title=get_text(language, "global_leaderboard_title"),
            description=get_text(language, "global_leaderboard_description"),
            color=disnake.Color.gold(),
        )
        sections = (
            ("global_leaderboard_creators", creators, "author_id", "questions", "global_leaderboard_questions"),
            ("global_leaderboard_responders", responders, "user_id", "answers", "global_leaderboard_answers"),
            ("global_leaderboard_streaks", streaks, "user_id", "streak", "global_leaderboard_days"),
        )
        for title_key, rows, user_key, value_key, label_key in sections:
            label = get_text(language, label_key)
            value = _ranking_lines(rows, user_key, value_key, label)
            if not value:
                value = get_text(language, "global_leaderboard_empty")
            embed.add_field(
                name=get_text(language, title_key),
                value=value[:1024],
                inline=False,
            )

        embed.set_footer(text=get_text(language, "global_leaderboard_footer"))
        await record_success(
            inter,
            name="global_leaderboard",
            details="Global QOTD creator, responder and streak rankings viewed.",
        )
        await inter.edit_original_response(embed=embed, view=site_link_view(language, inter.guild_id, "global_leaderboard"))
