# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake

from disnake.ext import commands

from permissions import is_bot_owner_or_server_owner

from database import reset_qotd_counter, add_log
from locales import get_text, get_interaction_language


from audit import record_success, record_denied
from confirm import ConfirmView

logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="reset",
        contexts=disnake.InteractionContextTypes(guild=True),
        description="Reset the QOTD question counter"
    )
    async def qotd_reset(
        inter: disnake.ApplicationCommandInteraction,

    ):

        # ==========================================
        # IMMEDIATELY ACKNOWLEDGE DISCORD
        # ==========================================

        try:
            await inter.response.defer()

        except disnake.NotFound:
            logger.info("QOTD RESET: interaction already expired.")
            return

        ui_language = await get_interaction_language(inter)

        # ==========================================
        # SERVER CHECK
        # ==========================================

        if inter.guild is None:
            await inter.edit_original_response(
                content=(
                    get_text(ui_language, "server_only")
                )
            )
            return

        # ==========================================
        # BOT OWNER CHECK
        # ==========================================

        if not is_bot_owner_or_server_owner(inter):
            await record_denied(inter, name="reset", details="Permission denied.")
            await inter.edit_original_response(
                content=(
                    get_text(ui_language, "owner_only")
                )
            )
            return

        async def apply_reset(button_inter):
            try:
                await reset_qotd_counter(guild_id=inter.guild.id)
            except Exception as error:
                logger.exception("Database reset error", exc_info=error)
                await button_inter.edit_original_response(content=get_text(ui_language, "counter_reset_failed"), view=None)
                return
            try:
                await add_log(guild_id=inter.guild.id, action="reset", user_id=inter.author.id,
                              details=get_text(ui_language, "log_detail_reset_global"))
            except Exception:
                logger.exception("Failed to write counter reset log")
            key = "counter_reset_global"
            await record_success(inter, name="reset", details="QOTD counter reset completed.")
            await button_inter.edit_original_response(content=get_text(ui_language, key), view=None)

        view = ConfirmView(inter, ui_language, on_confirm=apply_reset,
                           cancelled_key="reset_cancelled", action_id="reset")
        await inter.edit_original_response(content=get_text(ui_language, "reset_confirm"), view=view,
                                           allowed_mentions=disnake.AllowedMentions.none())

