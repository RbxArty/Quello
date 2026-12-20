# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake

from disnake.ext import commands

from database import get_qotd_stats
from locales import get_text, get_interaction_language


from commands.site_links import site_link_view
from audit import record_success, record_denied

logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="stats",
        description="Show QOTD statistics for this server"
    )
    async def qotd_stats(
        inter: disnake.ApplicationCommandInteraction
    ):
        await inter.response.defer()
        ui_language = await get_interaction_language(inter)
        if inter.guild is None:

            await inter.edit_original_response(
                content=get_text(ui_language, "server_only")
            )

            return

        try:

            stats = await get_qotd_stats(
                inter.guild.id
            )

        except Exception as error:

            logger.exception("Statistics error", exc_info=error)

            await inter.edit_original_response(
                content=get_text(ui_language, "stats_failed")
            )

            return

        embed = disnake.Embed(
            title=get_text(ui_language, "stats_title"),
            description=(
                get_text(ui_language, "stats_description", guild=inter.guild.name)
            )
        )

        # Per-language totals and current QOTD numbers. A language is only
        # shown once it has actually been used on this server at least once;
        # languages that were never picked (total still at 0) are skipped.
        for language_key, stats_key, current_key, month_key in (
            ("english", "english", "current_english", "month_english"),
            ("russian", "russian", "current_russian", "month_russian"),
            ("german", "german", "current_german", "month_german"),
            ("french", "french", "current_french", "month_french"),
            ("italian", "italian", "current_italian", "month_italian"),
        ):
            if not stats[stats_key]:
                continue

            embed.add_field(
                name=get_text(ui_language, language_key),
                value=(
                    f"{get_text(ui_language, 'stat_total', value=stats[stats_key])}\n"
                    f"{get_text(ui_language, 'stat_this_month', value=stats[month_key])}\n"
                    f"{get_text(ui_language, 'stat_current_counter', value=stats[current_key])}"
                ),
                inline=True,
            )

        # ==========================================
        # TOTAL
        # ==========================================

        embed.add_field(
            name=get_text(ui_language, "total"),
            value=(
                f"{get_text(ui_language, 'stat_all_questions', value=stats['total'])}\n"
                f"{get_text(ui_language, 'stat_this_month', value=stats['month_total'])}\n"
                f"{get_text(ui_language, 'stat_this_week', value=stats['week_total'])}"
            ),
            inline=False
        )

        await record_success(inter, name="stats", details="QOTD statistics viewed.")

        await inter.edit_original_response(
            embed=embed, view=site_link_view(ui_language, inter.guild.id, "stats")
        )
