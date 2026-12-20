# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake
from disnake.ext import commands

from permissions import is_bot_owner_or_server_owner
from database import delete_logs
from locales import get_text, get_interaction_language



from audit import record_success, record_denied
from confirm import ConfirmView

logger = logging.getLogger(__name__)

def setup_commands(bot):

    @bot.slash_command(
        name="reset_logs",
        contexts=disnake.InteractionContextTypes(guild=True),
        description="Delete all QOTD logs from this server"
    )
    async def reset_logs(
        inter: disnake.ApplicationCommandInteraction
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
        # PERMISSION CHECK
        # BOT OWNER ONLY
        # ==========================================

        if not is_bot_owner_or_server_owner(inter):
            await record_denied(inter, name="reset_logs", details="Permission denied.")
            await inter.edit_original_response(
                content=get_text(ui_language, "owner_only")
            )
            return

        async def apply_reset_logs(button_inter):
            try:
                deleted = await delete_logs(inter.guild.id)
            except Exception as error:
                logger.exception("Reset logs error", exc_info=error)
                await button_inter.edit_original_response(content=get_text(ui_language, "logs_reset_failed"), view=None)
                return
            await record_success(inter, name="reset_logs", details="QOTD logs reset completed.")
            await button_inter.edit_original_response(content=get_text(ui_language, "logs_reset", count=deleted), view=None)

        view = ConfirmView(inter, ui_language, on_confirm=apply_reset_logs,
                           cancelled_key="reset_logs_cancelled", action_id="reset_logs")
        await inter.edit_original_response(content=get_text(ui_language, "reset_logs_confirm"), view=view,
                                           allowed_mentions=disnake.AllowedMentions.none())
