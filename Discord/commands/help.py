# Copyright (c) 2026 Quello. All rights reserved.
import disnake
from disnake.ext import commands
from locales import get_text, get_interaction_language


from audit import record_success, record_denied
from config import DASHBOARD_SITE_URL


def _split_long_text(text: str, limit: int = 1024) -> list[str]:
    """Split text into chunks of at most `limit` characters, preferring line breaks.

    Discord rejects embed field values longer than 1024 characters (error 50035),
    and some localized help strings (e.g. help_management_text in ru/de/fr/it)
    exceed that limit.
    """
    pieces = []
    for line in text.splitlines(keepends=True):
        while len(line) > limit:
            pieces.append(line[:limit])
            line = line[limit:]
        if line:
            pieces.append(line)
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) > limit:
            chunks.append(current)
            current = piece
        else:
            current += piece
    if current:
        chunks.append(current)
    return chunks


def add_help_field(embed, name: str, value: str, inline: bool = False) -> None:
    """Add a field to the help embed, splitting oversized values into several fields."""
    chunks = _split_long_text(value or "") or ["\u200b"]
    for chunk in chunks:
        embed.add_field(name=name, value=chunk, inline=inline)


def setup_commands(bot):

    @bot.slash_command(
        name="help",
        description="Show all available QOTD Bot commands"
    )
    async def help(inter: disnake.ApplicationCommandInteraction):
        await inter.response.defer()
        ui_language = await get_interaction_language(inter)

        embed = disnake.Embed(
            title=get_text(ui_language, "help_title"),
            description=get_text(ui_language, "help_description"),
            color=disnake.Color.blurple()
        )

        add_help_field(
            embed,
            get_text(ui_language, "help_qotd"),
            get_text(ui_language, "help_qotd_text"),
            inline=False
        )

        add_help_field(
            embed,
            get_text(ui_language, "category_help_title"),
            get_text(ui_language, "category_help"),
            inline=False
        )

        add_help_field(
            embed,
            get_text(ui_language, "achievement_help_title"),
            get_text(ui_language, "achievement_help_text"),
            inline=False
        )

        add_help_field(
            embed,
            get_text(ui_language, "help_stats"),
            get_text(ui_language, "help_stats_text"),
            inline=False
        )

        add_help_field(
            embed,
            get_text(ui_language, "global_leaderboard_title"),
            get_text(ui_language, "global_leaderboard_help"),
            inline=False
        )

        add_help_field(
            embed,
            get_text(ui_language, "help_management"),
            get_text(ui_language, "help_management_text"),
            inline=False
        )

        add_help_field(
            embed,
            get_text(ui_language, "help_other"),
            get_text(ui_language, "help_other_text"),
            inline=False
        )

        embed.set_footer(
            text=get_text(ui_language, "footer")
        )

        view = disnake.ui.View()

        terms_button = disnake.ui.Button(
            label=get_text(ui_language, "terms"),
            style=disnake.ButtonStyle.link,
            url="https://rbxarty.github.io/Quello/terms.html"
        )

        privacy_button = disnake.ui.Button(
            label=get_text(ui_language, "privacy"),
            style=disnake.ButtonStyle.link,
            url="https://rbxarty.github.io/Quello/privacy.html"
        )

        dashboard_button = disnake.ui.Button(
            label=get_text(ui_language, "dashboard"),
            style=disnake.ButtonStyle.link,
            url=f"{DASHBOARD_SITE_URL}/dashboard.html"
        )

        view.add_item(dashboard_button)
        view.add_item(terms_button)
        view.add_item(privacy_button)

        await record_success(inter, name="help", details="Help menu opened.")

        await inter.edit_original_response(
            embed=embed,
            view=view
        )
