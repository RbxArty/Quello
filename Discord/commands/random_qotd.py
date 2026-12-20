# Copyright (c) 2026 Quello. All rights reserved.
import logging
import disnake
from disnake.ext import commands
from database import get_settings, claim_command_interaction, list_qotd_categories, get_qotd_category, get_random_qotd_category
from locales import get_interaction_language, get_text
from permissions import can_manage_qotd, is_bot_owner_or_server_owner
from scheduled_qotd import generate_question, _recent_questions
from qotd_service import publish_qotd
from audit import record_event, record_denied, record_error

logger = logging.getLogger(__name__)


def setup_commands(bot):
    @bot.slash_command(
        name="random_qotd",
        description="Generate and publish an AI-created random QOTD instantly",
        contexts=disnake.InteractionContextTypes(guild=True),
    )
    async def random_qotd(
        inter: disnake.ApplicationCommandInteraction,
        category: str = commands.Param(description="Optional server QOTD category", default=None),
    ):
        await inter.response.defer(ephemeral=True)
        ui_language = await get_interaction_language(inter)
        if inter.guild is None:
            await inter.edit_original_response(content=get_text(ui_language, "server_only"))
            return
        try:
            claimed = await claim_command_interaction(inter.id, inter.guild.id, "random_qotd")
        except Exception:
            logger.exception("Could not claim random QOTD interaction")
            await inter.edit_original_response(content=get_text(ui_language, "database_save_failed"))
            return
        if not claimed:
            await inter.edit_original_response(content=get_text(ui_language, "qotd_duplicate_interaction"))
            return

        settings = await get_settings(inter.guild.id)
        if settings is None:
            await inter.edit_original_response(content=get_text(ui_language, "qotd_not_configured"))
            return
        if settings["maintenance_enabled"]:
            await inter.edit_original_response(content=get_text(ui_language, "qotd_maintenance"))
            return
        if settings["lock_enabled"]:
            await inter.edit_original_response(content=get_text(ui_language, "qotd_locked"))
            return
        if not can_manage_qotd(inter, settings):
            await record_denied(inter, name="random_qotd", details="QOTD manager role/owner permission denied.")
            await inter.edit_original_response(content=get_text(ui_language, "no_permission_qotd"))
            return

        language = settings["bot_language"] if settings["bot_language"] in ("en", "ru", "de", "fr", "it") else "en"
        try:
            selected_category = await get_qotd_category(inter.guild.id, category) if category else await get_random_qotd_category(inter.guild.id)
            if category and selected_category is None:
                names = [item["name"] for item in await list_qotd_categories(inter.guild.id)]
                await inter.edit_original_response(content=get_text(ui_language, "category_not_found", categories=", ".join(names) or "—"))
                return
            question = await generate_question(language, await _recent_questions(inter.guild.id), category_name=selected_category["name"] if selected_category else None)
            member_permissions = getattr(inter.author, "guild_permissions", None)
            allow_daily_limit_bypass = (
                is_bot_owner_or_server_owner(inter)
                or bool(getattr(member_permissions, "administrator", False))
            )
            result = await publish_qotd(
                guild=inter.guild, settings=settings, author_id=inter.author.id,
                question=question, language=language,
                category_id=selected_category["id"] if selected_category else None,
                allow_daily_limit_bypass=allow_daily_limit_bypass,
            )
        except Exception as exc:
            if getattr(exc, "code", None) == "daily_limit":
                await inter.edit_original_response(content=get_text(ui_language, "qotd_daily_limit"))
                return
            logger.exception("Random QOTD generation or publication failed")
            await record_error(inter, name="random_qotd", error=exc, details="AI-generated QOTD could not be published.")
            await inter.edit_original_response(content=get_text(ui_language, "random_qotd_failed"))
            return

        await record_event(guild_id=inter.guild.id, interaction_type="slash_command", name="random_qotd", status="success", user_id=inter.author.id, channel_id=result.get("channel_id"), target_id=result.get("message_id"), details=f"AI-generated QOTD #{result.get('number')} published instantly.")
        await inter.edit_original_response(content=get_text(ui_language, "random_qotd_success", channel=result.get("channel_name", "QOTD channel"), number=result.get("number")))
