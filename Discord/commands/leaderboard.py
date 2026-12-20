# Copyright (c) 2026 Quello. All rights reserved.
import logging

import disnake
from disnake.ext import commands

from database import (
    get_qotd_leaderboard,
    get_qotd_responder_leaderboard,
)
from locales import get_text, get_interaction_language


from commands.site_links import site_link_view
from audit import record_success, record_denied

logger = logging.getLogger(__name__)


def _member_mention(guild, user_id):
    member = guild.get_member(int(user_id))
    return member.mention if member is not None else f"<@{user_id}>"


def _build_ranking(guild, results, value_key, label):
    if not results:
        return f"*No {label.lower()} yet.*"

    medals = ["🥇", "🥈", "🥉"]
    lines = []

    for position, row in enumerate(results, start=1):
        user_id = row["author_id"] if value_key == "questions" else row["user_id"]
        value = row[value_key]
        prefix = medals[position - 1] if position <= 3 else f"**{position}.**"
        username = _member_mention(guild, user_id)
        lines.append(f"{prefix} {username} — **{value}** {label}")

    return "\n".join(lines)


def setup_commands(bot):

    @bot.slash_command(
        name="leaderboard",
        description="Show QOTD creator and responder leaderboards"
    )
    async def qotd_leaderboard(
        inter: disnake.ApplicationCommandInteraction,
    ):
        await inter.response.defer()
        ui_language = await get_interaction_language(inter)
        language = ui_language

        if inter.guild is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "server_only")
            )
            return

        try:
            creators = await get_qotd_leaderboard(
                guild_id=inter.guild.id,
                language=language,
                limit=10
            )
            responders = await get_qotd_responder_leaderboard(
                guild_id=inter.guild.id,
                language=language,
                limit=10
            )
        except Exception as error:
            logger.exception("Leaderboard error", exc_info=error)
            await inter.edit_original_response(
                content=get_text(ui_language, "leaderboard_failed")
            )
            return

        if language == "en":
            title = get_text(ui_language, "leaderboard_title_en")
        elif language == "ru":
            title = get_text(ui_language, "leaderboard_title_ru")
        else:
            title = get_text(ui_language, "leaderboard_title")

        creators_title = get_text(ui_language, "leaderboard_creators_title")
        responders_title = get_text(ui_language, "leaderboard_responders_title")
        creator_label = get_text(ui_language, "leaderboard_creator_label")
        responder_label = get_text(ui_language, "leaderboard_responder_label")
        empty_creators = get_text(ui_language, "leaderboard_empty_creators")
        empty_responders = get_text(ui_language, "leaderboard_empty_responders")

        creator_lines = []
        medals = ["🥇", "🥈", "🥉"]
        for position, row in enumerate(creators, start=1):
            user_id = row["author_id"]
            value = row["questions"]
            prefix = medals[position - 1] if position <= 3 else f"**{position}.**"
            creator_lines.append(
                f"{prefix} {_member_mention(inter.guild, user_id)} — **{value}** {creator_label}"
            )

        responder_lines = []
        for position, row in enumerate(responders, start=1):
            user_id = row["user_id"]
            value = row["answers"]
            prefix = medals[position - 1] if position <= 3 else f"**{position}.**"
            responder_lines.append(
                f"{prefix} {_member_mention(inter.guild, user_id)} — **{value}** {responder_label}"
            )

        embed = disnake.Embed(title=title)
        embed.add_field(
            name=creators_title,
            value="\n".join(creator_lines) if creator_lines else empty_creators,
            inline=False
        )
        embed.add_field(
            name=responders_title,
            value="\n".join(responder_lines) if responder_lines else empty_responders,
            inline=False
        )

        await record_success(inter, name="leaderboard", details="QOTD creator/responder leaderboards viewed.")

        await inter.edit_original_response(embed=embed, view=site_link_view(ui_language, inter.guild.id, "leaderboard"))
