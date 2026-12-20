# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake

from disnake.ext import commands

from database import get_qotd_history
from locales import get_text, get_interaction_language


# ==========================================
# HISTORY VIEW
# ==========================================

from audit import record_success, record_denied, record_interaction

class HistoryView(disnake.ui.View):

    def __init__(
        self,
        results,
        page=0,
        language="en"
    ):

        super().__init__(
            timeout=180
        )

        self.results = results
        self.page = page
        self.language = language

        self.per_page = 5

        self.total_pages = max(
            1,
            (
                len(results)
                + self.per_page
                - 1
            )
            // self.per_page
        )

        self.update_buttons()

    # ==========================================
    # BUTTONS
    # ==========================================

    def update_buttons(self):

        self.previous_button.disabled = (
            self.page <= 0
        )

        self.next_button.disabled = (
            self.page >= self.total_pages - 1
        )

    # ==========================================
    # PREVIOUS
    # ==========================================

    @disnake.ui.button(
        label="◀",
        style=disnake.ButtonStyle.secondary
    )
    async def previous_button(
        self,
        button,
        interaction
    ):

        if self.page > 0:

            self.page -= 1

        self.update_buttons()

        embed = create_history_embed(
            self.results,
            self.page,
            self.per_page,
            self.language
        )

        await interaction.response.edit_message(
            embed=embed,
            view=self
        )
        await record_interaction(
            interaction,
            "button",
            "history_previous",
            status="success",
            details="Previous history page opened.",
        )

    # ==========================================
    # NEXT
    # ==========================================

    @disnake.ui.button(
        label="▶",
        style=disnake.ButtonStyle.secondary
    )
    async def next_button(
        self,
        button,
        interaction
    ):

        if self.page < self.total_pages - 1:

            self.page += 1

        self.update_buttons()

        embed = create_history_embed(
            self.results,
            self.page,
            self.per_page,
            self.language
        )

        await interaction.response.edit_message(
            embed=embed,
            view=self
        )
        await record_interaction(
            interaction,
            "button",
            "history_next",
            status="success",
            details="Next history page opened.",
        )


# ==========================================
# CREATE EMBED
# ==========================================

def create_history_embed(
    results,
    page,
    per_page,
    ui_language="en"
):

    total_pages = max(
        1,
        (
            len(results)
            + per_page
            - 1
        )
        // per_page
    )

    start = (
        page * per_page
    )

    end = start + per_page

    page_results = results[
        start:end
    ]

    embed = disnake.Embed(
        title=get_text(ui_language, "history_title"),
        description=get_text(
            ui_language,
            "page_of",
            page=page + 1,
            total=total_pages
        )
    )

    for row in page_results:

        language = row["language"]

        flag = {"en": "🇬🇧", "ru": "🇷🇺", "de": "🇩🇪", "fr": "🇫🇷", "it": "🇮🇹"}.get(language, "🌐")

        qotd_number = row["qotd_number"]

        if qotd_number is None:

            qotd_number = row["id"]

        question = row["question"]

        created_at = row["created_at"]

        embed.add_field(
            name=(
                f"{flag} {get_text(ui_language, 'qotd_title', number=qotd_number).replace(':', '')}"
            ),
            value=(
                f"{question}\n"
                f"🕒 `{created_at}`"
            ),
            inline=False
        )

    return embed


# ==========================================
# COMMAND
# ==========================================

logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="history",
        description="Show QOTD history"
    )
    async def qotd_history(
        inter: disnake.ApplicationCommandInteraction,

        limit: int = commands.Param(
            description="Number of questions to load",
            default=20,
            ge=1,
            le=50
        )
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

            results = await get_qotd_history(
                guild_id=inter.guild.id,
                language=language,
                limit=limit
            )

        except Exception as error:

            logger.exception("History error", exc_info=error)

            await inter.edit_original_response(
                content=get_text(ui_language, "history_failed")
            )

            return

        if not results:

            await inter.edit_original_response(
                content=get_text(ui_language, "history_empty")
            )

            return

        view = HistoryView(
            results,
            language=ui_language
        )

        embed = create_history_embed(
            results,
            page=0,
            per_page=5,
            ui_language=ui_language
        )

        await record_success(inter, name="history", details="QOTD history viewed.")

        await inter.edit_original_response(
            embed=embed,
            view=view
        )
