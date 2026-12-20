# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake
from disnake.ext import commands

from permissions import is_bot_owner_or_server_owner

from database import get_logs, get_logs_count


LOGS_PER_PAGE = 10
from locales import get_text, get_interaction_language



logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="logs",
        description="Show and filter QOTD bot logs"
    )
    async def qotd_logs(
        inter: disnake.ApplicationCommandInteraction,

        action: str = commands.Param(
            default="all",
            description="Filter by action",
            choices=[
                disnake.OptionChoice("All actions", "all"),
                disnake.OptionChoice("Created", "create"),
                disnake.OptionChoice("Edited", "edit"),
                disnake.OptionChoice("Deleted", "delete"),
                disnake.OptionChoice("Counter reset", "reset"),
                disnake.OptionChoice("Config changed", "config"),
            ]
        ),

        user: disnake.Member = commands.Param(
            default=None,
            description="Show logs made by this user"
        ),

        qotd_id: int = commands.Param(
            default=None,
            description="Show logs for this QOTD ID",
            ge=1
        ),

        page: int = commands.Param(
            default=1,
            description="Page number",
            ge=1
        )
    ):

        await inter.response.defer()
        ui_language = await get_interaction_language(inter)

        # ==========================================
        # SERVER CHECK
        # ==========================================

        if inter.guild is None:
            await inter.edit_original_response(
                content=get_text(ui_language, "server_only")
            )
            return

        # ==========================================
        # PERMISSIONS
        # ==========================================

        if not is_bot_owner_or_server_owner(inter):
            await inter.edit_original_response(
                content=get_text(ui_language, "owner_only")
            )
            return

        filter_user_id = user.id if user else None

        # ==========================================
        # ACTION DISPLAY
        # ==========================================

        def action_display(raw_action):
            mapping = {
                "create": ("🟢", get_text(ui_language, "log_create")),
                "edit": ("🟡", get_text(ui_language, "log_edit")),
                "delete": ("🔴", get_text(ui_language, "log_delete")),
                "reset": ("🔄", get_text(ui_language, "log_reset")),
                "config": ("⚙️", get_text(ui_language, "log_config")),
            }

            return mapping.get(
                (raw_action or "").lower(),
                (
                    "🔹",
                    get_text(ui_language, "log_unknown")
                )
            )

        # ==========================================
        # BUILD EMBED
        # ==========================================

        def build_embed(
            rows,
            current_page,
            current_total,
            current_total_pages
        ):

            if current_total:
                start = (
                    (current_page - 1)
                    * LOGS_PER_PAGE
                    + 1
                )

                end = min(
                    start + len(rows) - 1,
                    current_total
                )

                description = (
                    get_text(ui_language, "logs_showing", start=start, end=end, total=current_total)
                )

            else:
                description = (
                    get_text(ui_language, "logs_no_match")
                )

            embed = disnake.Embed(
                title=get_text(ui_language, "logs_title"),
                description=description
            )

            # ======================================
            # FILTERS
            # ======================================

            filters = []

            if action != "all":
                action_key = f"action_{action}"
                filters.append(
                    get_text(ui_language, "filter_action", action=get_text(ui_language, action_key))
                )

            if user:
                filters.append(
                    get_text(ui_language, "filter_user", user=user.mention)
                )

            if qotd_id:
                filters.append(
                    get_text(ui_language, "filter_qotd", id=qotd_id)
                )

            if filters:
                embed.add_field(
                    name=get_text(ui_language, "filters"),
                    value=" • ".join(filters),
                    inline=False
                )

            # ======================================
            # LOG ENTRIES
            # ======================================

            for row in rows:

                emoji, title = action_display(
                    row["action"]
                )

                lines = [
                    (
                        f"👤 <@{row['user_id']}>"
                        if row["user_id"]
                        else f"👤 {get_text(ui_language, 'unknown')}"
                    )
                ]

                # QOTD NUMBER

                if row["qotd_number"] is not None:
                    lines.append(
                        get_text(ui_language, "log_qotd", number=row['qotd_number'])
                    )

                elif row["qotd_id"]:
                    lines.append(
                        get_text(ui_language, "log_qotd_id", id=row['qotd_id'])
                    )

                # QUESTION

                if row["question"]:

                    question = " ".join(
                        str(row["question"]).split()
                    )

                    if len(question) > 180:
                        question = (
                            question[:177]
                            + "..."
                        )

                    lines.append(
                        f"> {question}"
                    )

                # DETAILS

                if row["details"]:

                    details = str(
                        row["details"]
                    )

                    if len(details) > 300:
                        details = (
                            details[:297]
                            + "..."
                        )

                    lines.append(
                        get_text(ui_language, "log_details", details=details)
                    )

                # DATE

                lines.append(
                    get_text(ui_language, "log_time", time=row['created_at'])
                )

                embed.add_field(
                    name=f"{emoji} {title}",
                    value="\n".join(lines),
                    inline=False
                )

            # ======================================
            # FOOTER
            # ======================================

            embed.set_footer(
                text=(
                    get_text(ui_language, "logs_page", page=current_page, total=current_total_pages)
                )
            )

            return embed

        # ==========================================
        # GET INITIAL LOG COUNT
        # ==========================================

        try:

            total = await get_logs_count(
                guild_id=inter.guild.id,
                action=action,
                user_id=filter_user_id,
                qotd_id=qotd_id
            )

            total_pages = max(
                1,
                (
                    total
                    + LOGS_PER_PAGE
                    - 1
                )
                // LOGS_PER_PAGE
            )

            page = min(
                page,
                total_pages
            )

        except Exception as error:

            logger.info(
                "QOTD LOGS COUNT ERROR:"
            )
            logger.exception("Logs database error", exc_info=error)

            await inter.edit_original_response(
                content=get_text(ui_language, "logs_failed")
            )

            return

        # ==========================================
        # GET INITIAL LOGS
        # ==========================================

        try:

            results = await get_logs(
                guild_id=inter.guild.id,
                limit=LOGS_PER_PAGE,
                action=action,
                user_id=filter_user_id,
                qotd_id=qotd_id,
                offset=(
                    (page - 1)
                    * LOGS_PER_PAGE
                )
            )

        except Exception as error:

            logger.info(
                "QOTD LOGS ERROR:"
            )
            logger.exception("Logs database error", exc_info=error)

            await inter.edit_original_response(
                content=get_text(ui_language, "logs_failed")
            )

            return

        # ==========================================
        # LOGS VIEW
        # ==========================================

        class LogsView(disnake.ui.View):

            def __init__(self):

                super().__init__(
                    timeout=180
                )

                self.current_page = page

                # ==================================
                # PREVIOUS
                # ==================================

                self.previous_button = (
                    disnake.ui.Button(
                        label=get_text(ui_language, "previous"),
                        emoji="◀️",
                        style=(
                            disnake.ButtonStyle.secondary
                        ),
                        disabled=(
                            self.current_page <= 1
                        )
                    )
                )

                # ==================================
                # REFRESH
                # ==================================

                self.refresh_button = (
                    disnake.ui.Button(
                        label=get_text(ui_language, "refresh"),
                        emoji="🔄",
                        style=(
                            disnake.ButtonStyle.primary
                        )
                    )
                )

                # ==================================
                # NEXT
                # ==================================

                self.next_button = (
                    disnake.ui.Button(
                        label=get_text(ui_language, "next"),
                        emoji="▶️",
                        style=(
                            disnake.ButtonStyle.secondary
                        ),
                        disabled=(
                            self.current_page
                            >= total_pages
                        )
                    )
                )

                # ==================================
                # CALLBACKS
                # ==================================

                self.previous_button.callback = (
                    self.previous
                )

                self.refresh_button.callback = (
                    self.refresh_logs
                )

                self.next_button.callback = (
                    self.next
                )

                # ==================================
                # ADD BUTTONS
                # ==================================

                self.add_item(
                    self.previous_button
                )

                self.add_item(
                    self.refresh_button
                )

                self.add_item(
                    self.next_button
                )

            # ======================================
            # INTERACTION CHECK
            # ======================================

            async def interaction_check(
                self,
                button_inter
            ):

                if (
                    button_inter.author.id
                    != inter.author.id
                ):

                    await button_inter.response.send_message(
                        (
                            get_text(ui_language, "buttons_owner")
                        ),
                        ephemeral=True
                    )

                    return False

                return True

            # ======================================
            # UPDATE PAGE
            # ======================================

            async def update_page(
                self,
                button_inter
            ):

                try:

                    # ------------------------------
                    # DEFER BUTTON INTERACTION
                    # ------------------------------

                    await button_inter.response.defer()

                    # ------------------------------
                    # GET FRESH TOTAL
                    # ------------------------------

                    fresh_total = await get_logs_count(
                        guild_id=inter.guild.id,
                        action=action,
                        user_id=filter_user_id,
                        qotd_id=qotd_id
                    )

                    fresh_total_pages = max(
                        1,
                        (
                            fresh_total
                            + LOGS_PER_PAGE
                            - 1
                        )
                        // LOGS_PER_PAGE
                    )

                    # ------------------------------
                    # FIX CURRENT PAGE
                    # ------------------------------

                    if (
                        self.current_page
                        > fresh_total_pages
                    ):

                        self.current_page = (
                            fresh_total_pages
                        )

                    # ------------------------------
                    # GET FRESH LOGS
                    # ------------------------------

                    fresh_results = await get_logs(
                        guild_id=inter.guild.id,
                        limit=LOGS_PER_PAGE,
                        action=action,
                        user_id=filter_user_id,
                        qotd_id=qotd_id,
                        offset=(
                            (
                                self.current_page - 1
                            )
                            * LOGS_PER_PAGE
                        )
                    )

                    # ------------------------------
                    # UPDATE BUTTONS
                    # ------------------------------

                    self.previous_button.disabled = (
                        self.current_page <= 1
                    )

                    self.next_button.disabled = (
                        self.current_page
                        >= fresh_total_pages
                    )

                    # ------------------------------
                    # UPDATE MESSAGE
                    # ------------------------------

                    await button_inter.edit_original_response(
                        embed=build_embed(
                            fresh_results,
                            self.current_page,
                            fresh_total,
                            fresh_total_pages
                        ),
                        view=self
                    )

                except Exception as error:

                    logger.info(
                        "QOTD LOGS PAGINATION ERROR:"
                    )
                    logger.exception("Logs database error", exc_info=error)

                    try:

                        await button_inter.followup.send(
                            get_text(ui_language, "logs_update_failed"),
                            ephemeral=True
                        )

                    except Exception:
                        pass

            # ======================================
            # PREVIOUS BUTTON
            # ======================================

            async def previous(
                self,
                button_inter
            ):

                if self.current_page > 1:
                    self.current_page -= 1

                await self.update_page(
                    button_inter
                )

            # ======================================
            # NEXT BUTTON
            # ======================================

            async def next(
                self,
                button_inter
            ):

                # update_page() fetches the fresh total and clamps the page.
                # Do not perform a database query before deferring the button
                # interaction, or a slow query could make the interaction expire.
                self.current_page += 1

                await self.update_page(
                    button_inter
                )

            # ======================================
            # REFRESH BUTTON
            # ======================================

            async def refresh_logs(
                self,
                button_inter
            ):

                # Refresh stays on the same page
                await self.update_page(
                    button_inter
                )

        # ==========================================
        # CREATE VIEW
        # ==========================================

        view = LogsView()

        # ==========================================
        # SEND PUBLIC LOGS MESSAGE
        # ==========================================

        await inter.edit_original_response(
            embed=build_embed(
                results,
                page,
                total,
                total_pages
            ),
            view=view
        )